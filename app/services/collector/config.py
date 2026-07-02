# -*- coding: utf-8 -*-
"""Collector-Konfiguration aus Umgebungsvariablen."""

import os

COLLECTOR_ENABLED = os.getenv("COLLECTOR_ENABLED", "true").lower() == "true"
COLLECTOR_TIME = os.getenv("COLLECTOR_TIME", "00:05")

# Sensor-URLs (echte Displaywerte)
URL_P1METER = os.getenv("P1METERS_SENSOR_URL", "http://10.1.1.48/api/v1/data")
URL_WATER = os.getenv("WATER_SENSOR_URL", "http://10.1.1.68/sensor/wasseruhr_anzeige")
URL_GAS = os.getenv("GASMETER_SENSOR_URL", "http://10.1.1.246/sensor/wug_gasz_hler_anzeige")
URL_WARMWATER = os.getenv("WARMWASSER_SENSOR_URL", "http://10.1.1.59/sensor/heizung_warmwasser_anzeige")

# DB-Pfade (read-only)
DB_PICO = os.getenv("COLLECTOR_DB_PICO", "/app_data/hc_pico/data/pv_data.db")
DB_HWP1 = os.getenv("COLLECTOR_DB_HWP1", "/app_data/hc_hwp1/data/energy.db")

# CSV historische Monats-Zählerstände
DISPLAYVALUES_CSV = os.getenv("DISPLAYVALUES_CSV", "data/verbrauch_displayvalues.csv")

HTTP_TIMEOUT = 10
