# -*- coding: utf-8 -*-
"""DB-Schema und Initialisierung für meter_readings."""

import sqlite3
from app.core.config import DB_PATH

CREATE_METER_READINGS = """
CREATE TABLE IF NOT EXISTS meter_readings (
    date TEXT PRIMARY KEY,
    -- Strom (echte Displaywerte vom P1 Meter)
    ht_total REAL,
    nt_total REAL,
    einsp_total REAL,
    -- Strom Tagesverbrauch (aus hc_hwp1 daily_summary)
    bezug_day REAL DEFAULT 0,
    einsp_day REAL DEFAULT 0,
    -- PV (hc_pico DB)
    pv_total REAL,
    -- Gas/Wasser/Warmwasser (echte Displaywerte von ESPHome)
    gas_total REAL,
    wasser_total REAL,
    warmwasser_total REAL,
    -- Meta
    collected_at TEXT,
    source TEXT DEFAULT 'sensor'
)
"""


def init_collector_db():
    """Erstellt die meter_readings Tabelle falls nicht vorhanden."""
    conn = sqlite3.connect(DB_PATH)
    conn.execute(CREATE_METER_READINGS)
    conn.commit()
    conn.close()
