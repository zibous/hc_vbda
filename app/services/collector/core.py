# -*- coding: utf-8 -*-
"""Kern-Logik: Tägliches Collecting und Backfill."""

import sqlite3
from datetime import datetime, timedelta, date

from app.core.config import DB_PATH
from app.core.logging import setup_logger
from app.core.webhook import notify_ha
from app.services.collector.sensors import (
    read_all_sensors, read_pico, read_hwp1_daily,
)
from app.services.collector.month_closing import run_month_closing

log = setup_logger("collector.core")


def collect_today():
    """Liest aktuelle Sensor-Zählerstände + gestrigen Tagesverbrauch.

    Wird täglich um 00:05 aufgerufen. Speichert unter dem gestrigen Datum
    und führt einen vorläufigen Monatsabschluss durch.
    """
    today = datetime.now().strftime("%Y-%m-%d")
    yesterday = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")

    log.info(f"Collector: Lese Sensoren, speichere unter {yesterday}")

    # Echte Displaywerte von Sensoren (aktueller Stand)
    sensors = read_all_sensors()

    # PV aus hc_pico DB
    pv = read_pico(today)

    # Tagesverbrauch von GESTERN (erst nach Mitternacht komplett)
    hwp1 = read_hwp1_daily(yesterday)

    # Speichern unter gestrigem Datum
    _save_reading(yesterday, sensors, pv, hwp1)

    # Vorläufiger Monatsabschluss
    yesterday_date = datetime.strptime(yesterday, "%Y-%m-%d").date()
    run_month_closing(yesterday_date.year, yesterday_date.month)


def collect_date(target_date: str):
    """Backfill: Holt nur Tagesverbrauch aus hc_hwp1 + PV für ein historisches Datum.

    Sensor-Werte können nicht historisch abgefragt werden –
    nur der PV-Zählerstand und der Tagesverbrauch sind rückwirkend verfügbar.
    """
    hwp1 = read_hwp1_daily(target_date)
    pv = read_pico(target_date)

    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        INSERT INTO meter_readings (date, pv_total, bezug_day, einsp_day, collected_at, source)
        VALUES (?, ?, ?, ?, datetime('now'), 'backfill')
        ON CONFLICT(date) DO UPDATE SET
            pv_total = COALESCE(excluded.pv_total, meter_readings.pv_total),
            bezug_day = CASE WHEN excluded.bezug_day > 0 THEN excluded.bezug_day ELSE meter_readings.bezug_day END,
            einsp_day = CASE WHEN excluded.einsp_day > 0 THEN excluded.einsp_day ELSE meter_readings.einsp_day END
    """, (target_date, pv, hwp1.get("bezug_day", 0), hwp1.get("einsp_day", 0)))
    conn.commit()
    conn.close()


def backfill_range(from_date: str, to_date: str, close_months: bool = False) -> dict:
    """Backfill Tagesverbräuche (hc_hwp1 + PV) für einen Zeitraum."""
    start = datetime.strptime(from_date, "%Y-%m-%d").date()
    end = datetime.strptime(to_date, "%Y-%m-%d").date()

    days_collected = 0
    errors = []
    current = start

    while current <= end:
        try:
            collect_date(current.strftime("%Y-%m-%d"))
            days_collected += 1
        except Exception as e:
            errors.append(f"{current}: {e}")
        current += timedelta(days=1)

    months_closed = []
    if close_months:
        m = start.replace(day=1)
        while m <= end:
            m_end = (date(m.year, m.month + 1, 1) - timedelta(days=1)) if m.month < 12 else date(m.year, 12, 31)
            if m_end <= end:
                try:
                    run_month_closing(m.year, m.month)
                    months_closed.append(f"{m.year}-{m.month:02d}")
                except Exception as e:
                    errors.append(f"close {m.year}-{m.month:02d}: {e}")
            m = date(m.year + (1 if m.month == 12 else 0), (m.month % 12) + 1, 1)

    log.info(f"Backfill fertig: {days_collected} Tage, {len(months_closed)} Abschlüsse")
    return {"days_collected": days_collected, "months_closed": months_closed, "errors": errors}


# ─── Intern ──────────────────────────────────────────────

def _save_reading(target_date: str, sensors: dict, pv: float | None, hwp1: dict):
    """Speichert Tages-Zählerstand in meter_readings."""
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        INSERT INTO meter_readings
            (date, ht_total, nt_total, einsp_total, pv_total,
             bezug_day, einsp_day,
             gas_total, wasser_total, warmwasser_total,
             collected_at, source)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, datetime('now'), 'sensor')
        ON CONFLICT(date) DO UPDATE SET
            ht_total = COALESCE(excluded.ht_total, meter_readings.ht_total),
            nt_total = COALESCE(excluded.nt_total, meter_readings.nt_total),
            einsp_total = COALESCE(excluded.einsp_total, meter_readings.einsp_total),
            pv_total = COALESCE(excluded.pv_total, meter_readings.pv_total),
            bezug_day = CASE WHEN excluded.bezug_day > 0 THEN excluded.bezug_day ELSE meter_readings.bezug_day END,
            einsp_day = CASE WHEN excluded.einsp_day > 0 THEN excluded.einsp_day ELSE meter_readings.einsp_day END,
            gas_total = COALESCE(excluded.gas_total, meter_readings.gas_total),
            wasser_total = COALESCE(excluded.wasser_total, meter_readings.wasser_total),
            warmwasser_total = COALESCE(excluded.warmwasser_total, meter_readings.warmwasser_total),
            collected_at = datetime('now'),
            source = 'sensor'
    """, (
        target_date,
        sensors.get("ht_total"),
        sensors.get("nt_total"),
        sensors.get("einsp_total"),
        pv,
        hwp1.get("bezug_day", 0),
        hwp1.get("einsp_day", 0),
        sensors.get("gas_total"),
        sensors.get("wasser_total"),
        sensors.get("warmwasser_total"),
    ))
    conn.commit()
    conn.close()
    log.info(f"Gespeichert: {target_date}")

    # Webhook: Tageswerte melden
    _notify_daily(target_date, sensors, pv, hwp1)


def _notify_daily(target_date: str, sensors: dict, pv: float | None, hwp1: dict):
    """Webhook: Tägliche Zählerstand-Meldung."""
    dt = datetime.strptime(target_date, "%Y-%m-%d")
    notify_ha(
        "collector_data",
        date=target_date,
        year=dt.year,
        month=dt.month,
        is_eom=False,
        meter_readings={
            "bezug_kwh": sensors.get("ht_total"),
            "einspeisung_kwh": sensors.get("einsp_total"),
            "pv_kwh": pv,
            "gas_m3": sensors.get("gas_total"),
            "wasser_m3": sensors.get("wasser_total"),
            "warmwasser_m3": sensors.get("warmwasser_total"),
        },
        consumption={
            "bezug_kwh": hwp1.get("bezug_day", 0),
            "einspeisung_kwh": hwp1.get("einsp_day", 0),
            "pv_kwh": 0,
            "gas_m3": 0,
            "wasser_m3": 0,
            "warmwasser_m3": 0,
        },
    )
