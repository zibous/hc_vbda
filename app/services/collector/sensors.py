# -*- coding: utf-8 -*-
"""Sensor-Abfragen: liest echte Displaywerte von den Geräten."""

import sqlite3
import requests

from app.core.logging import setup_logger
from app.services.collector.config import (
    URL_P1METER, URL_WATER, URL_GAS, URL_WARMWATER,
    DB_PICO, DB_HWP1, HTTP_TIMEOUT,
)

log = setup_logger("collector.sensors")


def read_p1meter() -> dict:
    """Liest Strom-Zählerstände vom P1 Meter (Import/Export kWh)."""
    try:
        r = requests.get(URL_P1METER, timeout=HTTP_TIMEOUT)
        r.raise_for_status()
        data = r.json()
        ht = data.get("total_power_import_kwh") or data.get("total_power_import_t1_kwh", 0)
        einsp = data.get("total_power_export_kwh") or data.get("total_power_export_t1_kwh", 0)
        log.info(f"P1 Meter: Import={ht:.1f} kWh, Export={einsp:.1f} kWh")
        return {"ht_total": ht, "nt_total": 0, "einsp_total": einsp}
    except Exception as e:
        log.warning(f"P1 Meter nicht erreichbar: {e}")
        return {"ht_total": None, "nt_total": None, "einsp_total": None}


def read_esphome_sensor(url: str, name: str) -> float | None:
    """Liest einen ESPHome Sensor-Wert (JSON mit 'value' Feld)."""
    try:
        r = requests.get(url, timeout=HTTP_TIMEOUT)
        r.raise_for_status()
        data = r.json()
        value = data.get("value", 0)
        log.info(f"Sensor {name}: {value}")
        return value
    except Exception as e:
        log.warning(f"Sensor {name} ({url}) nicht erreichbar: {e}")
        return None


def read_all_sensors() -> dict:
    """Liest alle Sensor-Displaywerte (Strom, Gas, Wasser, Warmwasser)."""
    p1 = read_p1meter()
    return {
        "ht_total": p1.get("ht_total"),
        "nt_total": p1.get("nt_total"),
        "einsp_total": p1.get("einsp_total"),
        "gas_total": read_esphome_sensor(URL_GAS, "Gas"),
        "wasser_total": read_esphome_sensor(URL_WATER, "Wasser"),
        "warmwasser_total": read_esphome_sensor(URL_WARMWATER, "Warmwasser"),
    }


def read_pico(target_date: str) -> float | None:
    """Liest PV-Gesamtertrag aus hc_pico DB (read-only)."""
    try:
        conn = sqlite3.connect(f"file:{DB_PICO}?mode=ro", uri=True)
        conn.row_factory = sqlite3.Row
        row = conn.execute("""
            SELECT total_energy FROM pv_readings
            WHERE date <= ? AND total_energy > 0
            ORDER BY timestamp DESC LIMIT 1
        """, (target_date,)).fetchone()
        conn.close()
        return row["total_energy"] if row else None
    except Exception as e:
        log.warning(f"hc_pico DB nicht lesbar: {e}")
        return None


def read_hwp1_daily(target_date: str) -> dict:
    """Liest Tagesverbrauch (bezug/einspeisung kWh) aus hc_hwp1 daily_summary."""
    try:
        conn = sqlite3.connect(f"file:{DB_HWP1}?mode=ro", uri=True)
        conn.row_factory = sqlite3.Row
        row = conn.execute("""
            SELECT bezug_kwh, einspeisung_kwh FROM daily_summary WHERE date = ?
        """, (target_date,)).fetchone()
        conn.close()
        if row:
            return {"bezug_day": row["bezug_kwh"] or 0, "einsp_day": row["einspeisung_kwh"] or 0}
        return {"bezug_day": 0, "einsp_day": 0}
    except Exception as e:
        log.warning(f"hc_hwp1 DB nicht lesbar: {e}")
        return {"bezug_day": 0, "einsp_day": 0}
