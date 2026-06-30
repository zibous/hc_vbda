# app/services/kpi_service.py
"""KPI-Service für hc_vbda – liefert Verbrauchsübersicht für das zentrale Dashboard."""

from datetime import datetime

from app.core.config import KPI_APP_ID, KPI_APP_NAME, KPI_ICON, KPI_URL
from app.core.logging import setup_logger
from app.schemas.kpi import KpiHero, KpiIndicator, KpiMetric, KpiResponse
from app.services.costs import calc_month_costs
from app.services.database import get_latest_month, get_months, get_year_summary

log = setup_logger("kpi_service")

_MONATE = {
    1: "Januar", 2: "Februar", 3: "März", 4: "April",
    5: "Mai", 6: "Juni", 7: "Juli", 8: "August",
    9: "September", 10: "Oktober", 11: "November", 12: "Dezember",
}


class KpiService:
    """Aggregiert Verbrauchs-KPI-Daten."""

    def get_kpis(self) -> KpiResponse:
        now = datetime.now()
        current_year = now.year

        # Letzter verfügbarer Monat
        latest = get_latest_month()
        if not latest:
            return KpiResponse(
                app_id=KPI_APP_ID,
                app_name=KPI_APP_NAME,
                icon=KPI_ICON,
                url=KPI_URL,
                status="error",
                ts=now.isoformat(timespec="seconds"),
                hero=KpiHero(value="–", unit="", label="Keine Daten"),
            )

        # Kosten für den letzten Monat
        costs = calc_month_costs(latest)
        kosten_gesamt = costs.get("kosten_gesamt", 0)

        # Jahressummary bis jetzt
        year_sum = get_year_summary(current_year)
        jahr_strom = round((year_sum.get("Tagstrom", 0) or 0) + (year_sum.get("Nachtstrom", 0) or 0), 0)
        jahr_gas = round(year_sum.get("Gas", 0) or 0, 0)
        jahr_pv = round(year_sum.get("Photovoltaik", 0) or 0, 0)

        # Sparkline: monatliche Gesamtkosten des laufenden Jahres
        months = get_months(current_year)
        sparkline = []
        for m in months:
            mc = calc_month_costs(m)
            sparkline.append(round(mc.get("kosten_gesamt", 0), 1))

        # Trend: Vergleich letzter Monat vs. gleicher Monat Vorjahr
        trend_pct = None
        prev_year_months = get_months(current_year - 1)
        latest_monat = latest.get("monat")
        if latest_monat and prev_year_months:
            prev_same = next(
                (m for m in prev_year_months if m.get("monat") == latest_monat), None
            )
            if prev_same:
                prev_costs = calc_month_costs(prev_same)
                prev_gesamt = prev_costs.get("kosten_gesamt", 0)
                if prev_gesamt > 0:
                    trend_pct = round(
                        (kosten_gesamt - prev_gesamt) / prev_gesamt * 100, 1
                    )

        # Detail-Zeile
        monat_name = _MONATE.get(latest.get("monat", 0), "")
        detail = f"Letzter Monat: {monat_name} {latest.get('jahr', '')}"

        # Label
        label = f"Strom {int(jahr_strom)} kWh · Gas {int(jahr_gas)} kWh · PV {int(jahr_pv)} kWh"

        return KpiResponse(
            app_id=KPI_APP_ID,
            app_name=KPI_APP_NAME,
            icon=KPI_ICON,
            url=KPI_URL,
            status="ok",
            ts=now.isoformat(timespec="seconds"),
            hero=KpiHero(
                value=round(kosten_gesamt, 0),
                unit="€",
                label=label,
            ),
            detail=detail,
            indicator=KpiIndicator(
                type="sparkline",
                values=sparkline,
                trend_pct=trend_pct,
                period=f"{len(sparkline)} Monate",
            ),
            metrics=[
                KpiMetric(label="Strom", value=int(jahr_strom), unit="kWh"),
                KpiMetric(label="Gas", value=int(jahr_gas), unit="kWh"),
                KpiMetric(label="PV", value=int(jahr_pv), unit="kWh"),
                KpiMetric(label="Kosten/Monat", value=round(kosten_gesamt, 1), unit="€"),
            ],
        )
