# -*- coding: utf-8 -*-
"""
Kostenberechnung aus costs.yaml
================================
Lädt Preise aus YAML, cached bis sich die Datei ändert.
Gas-Periodenlogik: 01.09. bis 31.08. des Folgejahres.
"""

from pathlib import Path

from app.core.config import COSTS_YAML
from app.core.logging import setup_logger

log = setup_logger("costs")

# Cache
_prices = {}
_mtime = 0.0


def _load():
    """Lädt Preise aus costs.yaml, cached bis sich die Datei ändert."""
    global _prices, _mtime

    p = Path(COSTS_YAML)
    if not p.exists():
        log.warning("Kostendatei nicht gefunden: %s", COSTS_YAML)
        return _prices

    mt = p.stat().st_mtime
    if mt == _mtime and _prices:
        return _prices

    try:
        import yaml

        with open(p, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}

        prices = {"SE": {}, "EP": {}, "GAS": {}, "WASSER": {}}
        for year_key, vals in data.items():
            if not isinstance(vals, dict):
                continue
            try:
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

        _prices = prices
        _mtime = mt
        log.info("Preise geladen aus %s", COSTS_YAML)
    except Exception:
        log.exception("Fehler beim Laden der Preise")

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
