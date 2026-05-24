# -*- coding: utf-8 -*-

"""
Dashboard Aggregation Service
=============================
Bündelt alle Daten für das Frontend-Dashboard.
"""

from datetime import datetime

from app.core.cache_registry import dashboard_cache as _cache
from app.services.costs import get_all_prices, get_price

from app.services.database import (
    COLUMNS,
    get_latest_month,
    get_months,
    get_seasonal_averages,
    get_yearly_comparison,
)

from app.services.trend import (
    longterm_trend,
    trend_line,
    year_forecast,
)


# =========================
# CONFIG CONSTANTS
# =========================
TREND_FIELDS = (
    "Strombezug",
    "Photovoltaik",
    "Einspeisung",
    "Gas",
    "Wasser",
    "Warmwasser",
)

LONGTERM_FIELDS = (
    ("Strom", "Strom"),
    ("PV", "PV"),
    ("Gas", "Gas"),
    ("Wasser", "Wasser"),
    ("Warmwasser", "Warmwasser"),
)


# =========================
# TREND DATA
# =========================
def build_trend_data(year: int) -> dict:
    """Trend- und Forecastdaten für ein Jahr."""
    months = get_months(year)
    seasonal = get_seasonal_averages(year)

    result = {}

    for key in TREND_FIELDS:
        values = [m.get(key, 0) or 0 for m in months]

        monthly = {
            m["monat"]: m.get(key, 0) or 0
            for m in months
        }

        seasonal_key = {
            monat: data.get(key, 0) or 0
            for monat, data in seasonal.items()
        }

        result[key] = {
            "trend_line": trend_line(values),
            "forecast": year_forecast(
                monthly,
                seasonal_avg=seasonal_key,
            ),
        }

    return result


# =========================
# LONGTERM DATA
# =========================
def build_longterm_data(comparison: list[dict]) -> dict:
    """Langzeittrends über mehrere Jahre."""
    years = [d["jahr"] for d in comparison]

    result = {"years": years}

    for key, field in LONGTERM_FIELDS:
        values = [
            float(d.get(field, 0) or 0)
            for d in comparison
        ]

        result[key] = longterm_trend(values)

    return result


# =========================
# COMPARISON DATA
# =========================
def build_comparison_data() -> list[dict]:
    """Jahresvergleich inklusive Kostenberechnung."""
    data = get_yearly_comparison()

    for d in data:
        jahr = d["jahr"]

        se = get_price("SE", jahr)
        ep = get_price("EP", jahr)
        gas_p = get_price("GAS", jahr)
        wasser_p = get_price("WASSER", jahr)

        strom = d.get("Strom", 0) or 0
        einspeisung = d.get("Einspeisung", 0) or 0
        gas = d.get("Gas", 0) or 0
        wasser = d.get("Wasser", 0) or 0

        kosten_strom = round(strom * se, 2)
        kosten_einspeisung = round(einspeisung * ep, 2)
        kosten_gas = round(gas * gas_p, 2)
        kosten_wasser = round(wasser * wasser_p, 2)

        d["kosten_strom"] = kosten_strom
        d["kosten_einspeisung"] = kosten_einspeisung
        d["kosten_gas"] = kosten_gas
        d["kosten_wasser"] = kosten_wasser

        d["kosten_netto"] = round(
            kosten_strom
            - kosten_einspeisung
            + kosten_gas
            + kosten_wasser,
            2,
        )

        months = get_months(jahr)

        d["monate"] = len([
            m for m in months
            if any((m.get(c, 0) or 0) > 0 for c in COLUMNS)
        ])

    return data


# =========================
# DASHBOARD CORE (CACHE)
# =========================
def get_dashboard_data() -> dict:
    """Komplette Dashboard-Daten (mit Cache)."""

    # Cache hit
    if _cache.is_valid():
        return _cache.get()

    current_year = datetime.now().year
    comparison = build_comparison_data()

    data = {
        "generated": datetime.now().isoformat(),
        "latest": get_latest_month(),
        "comparison": comparison,
        "trend": build_trend_data(current_year),
        "longterm": build_longterm_data(comparison),
        "costs": get_all_prices(),
    }

    # Cache write
    _cache.set(data)

    return data


# =========================
# LONGTERM ONLY
# =========================
def build_longterm_only() -> dict:
    """Langzeitdaten unabhängig vom Dashboard."""
    comparison = get_yearly_comparison()

    years = [d["jahr"] for d in comparison]
    result = {"years": years}

    for key, field in [
        ("Strom", "Strom"),
        ("PV", "PV"),
        ("Gas", "Gas"),
        ("Wasser", "Wasser"),
        ("Warmwasser", "Warmwasser"),
    ]:
        values = [float(d[field] or 0) for d in comparison]
        result[key] = longterm_trend(values)

    return result
