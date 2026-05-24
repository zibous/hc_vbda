# -*- coding: utf-8 -*-
"""
Daten-API Routes
=================
Alle REST-Endpoints für Verbrauchsdaten.
"""

from fastapi import APIRouter, Query
from fastapi.responses import JSONResponse

from app.services.costs import (
    add_costs_to_months,
    calc_costs_summary,
    get_all_prices,
    get_price,
)

from app.services.database import (
    COLUMNS,
    get_all_years,
    get_latest_month,
    get_months,
    get_months_range,
    get_two_years,
    get_year_summary,
    get_yearly_comparison,
)

# from app.services.trend import longterm_trend

from app.services.dashboard import (
    get_dashboard_data,
    build_trend_data,
    build_comparison_data,
    build_longterm_only,
)

router = APIRouter()


# -----------------------------
# DASHBOARD (neu)
# -----------------------------
@router.get("/dashboarddata")
async def api_dashboarddata():
    """Aggregierte Daten für das Dashboard."""
    return get_dashboard_data()


# -----------------------------
# YEARS
# -----------------------------
@router.get("/years")
async def api_years():
    return get_all_years()


# -----------------------------
# RANGE
# -----------------------------
@router.get("/range")
async def api_range(
    from_: str = Query(..., alias="from"),
    to: str = Query(...),
):
    """GET /api/range?from=2025-01&to=2026-04 — Monatsdaten im Zeitraum"""
    try:
        from_y, from_m = int(from_[:4]), int(from_[5:7])
        to_y, to_m = int(to[:4]), int(to[5:7])
    except (ValueError, IndexError):
        return JSONResponse(
            {"error": "invalid format, use YYYY-MM"},
            status_code=400,
        )

    months = get_months_range(from_y, from_m, to_y, to_m)
    add_costs_to_months(months)

    summary = {}
    for col in COLUMNS:
        summary[col] = round(sum(m.get(col, 0) or 0 for m in months), 2)

    summary.update(calc_costs_summary(months))

    return {"months": months, "summary": summary}


# -----------------------------
# YEAR
# -----------------------------
@router.get("/year/{jahr}")
async def api_year(jahr: int):
    months = get_months(jahr)
    add_costs_to_months(months)

    return {
        "summary": get_year_summary(jahr),
        "months": months,
    }


# -----------------------------
# COMPARISON (JETZT AUS SERVICE)
# -----------------------------
@router.get("/comparison")
async def api_comparison():
    """Jahresvergleich inkl. Kosten."""
    return build_comparison_data()


# -----------------------------
# TWO YEARS COMPARE
# -----------------------------
@router.get("/compare/{jahr}")
async def api_compare(jahr: int):
    return get_two_years(jahr)


# -----------------------------
# LATEST
# -----------------------------
@router.get("/latest")
async def api_latest():
    return get_latest_month()


# -----------------------------
# TREND (JETZT AUS SERVICE)
# -----------------------------
@router.get("/trend/{jahr}")
async def api_trend(jahr: int):
    return build_trend_data(jahr)


# -----------------------------
# LONGTERM
# -----------------------------
@router.get("/longterm")
async def api_longterm():
    return build_longterm_only()


# -----------------------------
# COSTS
# -----------------------------
@router.get("/costs")
async def api_costs():
    """Preisentwicklung aus costs.yaml als Zeitreihe."""
    return get_all_prices()

