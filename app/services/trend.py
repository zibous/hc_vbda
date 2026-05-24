# -*- coding: utf-8 -*-
"""
Trend- und Prognoseberechnung
==============================
Lineare Regression, Jahresprognose, Langzeittrend.
"""

from statistics import mean


def linear_regression(values: list[float]) -> tuple[float, float]:
    """Gibt (slope, intercept) der linearen Regression zurück."""
    n = len(values)
    if n < 2:
        return 0.0, values[0] if values else 0.0
    xs = list(range(n))
    mx, my = mean(xs), mean(values)
    denom = sum((x - mx) ** 2 for x in xs)
    if denom == 0:
        return 0.0, my
    slope = sum((xs[i] - mx) * (values[i] - my) for i in range(n)) / denom
    intercept = my - slope * mx
    return slope, intercept


def trend_line(values: list[float], length: int | None = None) -> list[float]:
    """Trendlinie über values, optional auf length Punkte verlängert."""
    slope, intercept = linear_regression(values)
    n = length or len(values)
    return [round(intercept + slope * i, 2) for i in range(n)]


def year_forecast(monthly_values: dict[int, float], seasonal_avg: dict | None = None, total_months: int = 12) -> dict:
    """Saisonale Jahresprognose."""
    known = {m: v for m, v in monthly_values.items() if v > 0}
    if not known:
        return {"forecast": 0.0, "confidence": 0}

    known_sum = sum(known.values())
    known_months = len(known)

    if known_months == total_months:
        return {"forecast": round(known_sum, 2), "confidence": 100}

    missing_months = [m for m in range(1, total_months + 1) if m not in known]

    if seasonal_avg:
        missing_sum = sum(seasonal_avg.get(m, 0) for m in missing_months)
    else:
        missing_sum = (known_sum / known_months) * len(missing_months)

    confidence = round(known_months / total_months * 100)
    return {"forecast": round(known_sum + missing_sum, 2), "confidence": confidence}


def longterm_trend(yearly_values: list[float]) -> dict:
    """Langzeittrend über alle Jahre."""
    if len(yearly_values) < 2:
        return {"slope": 0, "trend_line": yearly_values, "direction": "neutral"}
    slope, _ = linear_regression(yearly_values)
    direction = "steigend" if slope > 0.5 else "fallend" if slope < -0.5 else "stabil"
    return {
        "slope": round(slope, 2),
        "trend_line": trend_line(yearly_values),
        "direction": direction,
    }
