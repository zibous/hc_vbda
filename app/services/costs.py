# -*- coding: utf-8 -*-
"""
Kostenberechnung aus energiepreise.yaml (Lokal mit HTTP-Fallback)
=================================================================
Lädt Preise primär lokal über COSTS_YAML, falls nicht vorhanden per HTTP
über COSTS_URL. Cached das Ergebnis mit Zeit-TTL (5 Min.).
Gas-Periodenlogik: 01.09. bis 31.08. des Folgejahres.
"""

import os
import time
from pathlib import Path
import requests
import yaml

from app.core.logging import setup_logger

log = setup_logger("costs")

# Cache
_prices: dict = {}
_last_fetch: float = 0.0
_CACHE_TTL: int = 300  # 5 Minuten Cache


def _get_env_clean(key: str, default: str = "") -> str:
    """Liest eine Umgebungsvariable sauber aus (ohne Anführungszeichen/Leerzeichen)."""
    return os.getenv(key, default).strip().strip('"').strip("'")


def _parse_yaml_content(raw_yaml: str) -> dict:
    """Parst den YAML-Text in die benötigte Preisstruktur."""
    data = yaml.safe_load(raw_yaml) or {}
    prices = {"SE": {}, "EP": {}, "GAS": {}, "WASSER": {}}

    for year_key, vals in data.items():
        if not isinstance(vals, dict):
            continue
        try:
            # Ignoriert automatisch 'perioden', 'batterie', 'pv_anlage'
            jahr = int(year_key)
        except (ValueError, TypeError):
            continue

        if "se" in vals:
            prices["SE"][jahr] = float(vals["se"])
        if "ep" in vals:
            prices["EP"][jahr] = float(vals["ep"])
        if "gas" in vals:
            prices["GAS"][jahr] = float(vals["gas"])
        if "wasser" in vals:
            prices["WASSER"][jahr] = float(vals["wasser"])

    return prices


def _load() -> dict:
    """Lädt Preise primär aus lokaler Datei (COSTS_YAML), Fallback auf HTTP (COSTS_URL)."""
    global _prices, _last_fetch

    now = time.time()
    if _prices and (now - _last_fetch) < _CACHE_TTL:
        return _prices

    raw_yaml = None
    source_used = None

    # 1. Versuch: Lokale Datei über COSTS_YAML
    yaml_path_str = _get_env_clean("COSTS_YAML")
    if yaml_path_str:
        yaml_path = Path(yaml_path_str)
        if yaml_path.is_file():
            try:
                raw_yaml = yaml_path.read_text(encoding="utf-8")
                source_used = f"lokaler Datei ({yaml_path})"
            except Exception:
                log.exception("Fehler beim Lesen der lokalen Datei %s – versuche HTTP-Fallback.", yaml_path)
        else:
            log.debug("Lokale Datei %s nicht gefunden – nutze HTTP-Fallback.", yaml_path)

    # 2. Versuch (Fallback): HTTP-Request über COSTS_URL
    if raw_yaml is None:
        url = _get_env_clean("COSTS_URL", "http://localhost/config/energiepreise.yaml")
        if not url:
            log.warning("Weder gültige COSTS_YAML noch COSTS_URL gesetzt.")
            return _prices

        try:
            response = requests.get(url, timeout=3)
            response.raise_for_status()
            raw_yaml = response.text
            source_used = f"URL ({url})"
        except Exception:
            log.exception("Fehler beim Laden der Preise von %s", url)
            return _prices

    # YAML verarbeiten und Cache aktualisieren
    try:
        prices = _parse_yaml_content(raw_yaml)
        if any(prices.values()):
            _prices = prices
            _last_fetch = now
            log.info("Preise erfolgreich geladen aus %s", source_used)
    except Exception:
        log.exception("Fehler beim Parsen der YAML-Daten aus %s", source_used)

    return _prices


def get_price(price_id: str, jahr: int) -> float:
    """Holt Preis für ein Kalenderjahr. Fallback auf Vorjahr (bis 5 Jahre)."""
    prices = _load()
    id_prices = prices.get(price_id, {})
    for y in range(jahr, jahr - 5, -1):
        p = id_prices.get(y, 0.0)
        if p > 0:
            return p
    return 0.0


def get_gas_price(jahr: int, monat: int) -> float:
    """Gaspreis unter Berücksichtigung der Abrechnungsperiode 01.09.–31.08."""
    lookup_year = jahr if monat >= 9 else jahr - 1
    return get_price("GAS", lookup_year)


def calc_month_costs(month_data: dict) -> dict:
    """Berechnet Kosten für einen Monatsdatensatz."""

    jahr = month_data.get("jahr", 2025)
    monat = month_data.get("monat", 1)

    se = get_price("SE", jahr)
    ep = get_price("EP", jahr)
    gas_p = get_gas_price(jahr, monat)
    wasser_p = get_price("WASSER", jahr)

    strom = (month_data.get("Tagstrom", 0) or 0) + (month_data.get("Nachtstrom", 0) or 0)
    einsp = month_data.get("Einspeisung", 0) or 0
    gas = month_data.get("Gas", 0) or 0
    wasser = month_data.get("Wasser", 0) or 0

    k_strom = round(strom * se, 2)
    k_einsp = round(einsp * ep, 2)
    k_gas = round(gas * gas_p, 2)
    k_wasser = round(wasser * wasser_p, 2)
    k_netto_strom = round(k_strom - k_einsp, 2)
    k_gesamt = round(k_netto_strom + k_gas + k_wasser, 2)

    return {
        "kosten_strom": k_strom,
        "kosten_einspeisung": k_einsp,
        "kosten_netto_strom": k_netto_strom,
        "kosten_gas": k_gas,
        "kosten_wasser": k_wasser,
        "kosten_gesamt": k_gesamt,
        "preis_se": se,
        "preis_ep": ep,
        "preis_gas": gas_p,
        "preis_wasser": wasser_p,
    }


def add_costs_to_months(months: list[dict]) -> list[dict]:
    """Fügt Kostenfelder zu einer Liste von Monatsdaten hinzu."""
    for m in months:
        m.update(calc_month_costs(m))
    return months


def calc_costs_summary(months: list[dict]) -> dict:
    """Berechnet Kosten-Zusammenfassung über mehrere Monate."""
    keys = [
        "kosten_strom",
        "kosten_einspeisung",
        "kosten_netto_strom",
        "kosten_gas",
        "kosten_wasser",
        "kosten_gesamt",
    ]
    summary = {k: 0.0 for k in keys}
    for m in months:
        costs = calc_month_costs(m) if "kosten_strom" not in m else m
        for k in keys:
            summary[k] += costs.get(k, 0)
    return {k: round(v, 2) for k, v in summary.items()}


def get_all_prices() -> dict:
    """Gibt alle Preise als Zeitreihe zurück."""
    prices = _load()
    all_years = set()
    for id_prices in prices.values():
        all_years.update(id_prices.keys())
    if not all_years:
        return {"years": [], "se": [], "ep": [], "gas": [], "wasser": []}

    years = sorted(all_years)
    return {
        "years": years,
        "se": [prices.get("SE", {}).get(y) for y in years],
        "ep": [prices.get("EP", {}).get(y) for y in years],
        "gas": [prices.get("GAS", {}).get(y) for y in years],
        "wasser": [prices.get("WASSER", {}).get(y) for y in years],
    }

