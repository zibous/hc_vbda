# -*- coding: utf-8 -*-
"""
Zentrale Konfiguration für home-verbrauchsdaten
================================================
Alle Einstellungen aus .env + sinnvolle Defaults.
"""

import os
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
APP_NAME = os.getenv("APP_NAME", "home-verbrauchsdaten")
APP_VERSION = os.getenv("APP_VERSION", "2.1.0")

# ----------- Pfade -----------
PATHS = {
    "root": PROJECT_ROOT,
    "config": PROJECT_ROOT / "config",
    "data": PROJECT_ROOT / "data",
    "logs": PROJECT_ROOT / "logs",
    "templates": PROJECT_ROOT / "frontend",
}

# ----------- Datenbank -----------
DB_PATH = os.getenv("DB_PATH", str(PROJECT_ROOT / "data" / "database.db"))
CSV_PATH = os.getenv("CSV_PATH", str(PROJECT_ROOT / "data" / "verbrauchsdaten.csv"))

# ----------- Kosten -----------
# COSTS_YAML=app/finance/energiepreise.yaml
# COSTS_URL=http://localhost/config/energiepreise.yaml

COSTS_YAML = os.getenv("COSTS_YAML", str(PROJECT_ROOT / "app"  / "finance" / "energiepreise.yaml"))

# ----------- Import Watcher -----------
IMPORT_DIR = os.getenv("IMPORT_DIR", str(PROJECT_ROOT / "data" / "import"))
IMPORT_DONE_DIR = os.getenv("IMPORT_DONE_DIR", str(PROJECT_ROOT / "data" / "import" / "done"))
IMPORT_POLL_SEC = int(os.getenv("IMPORT_POLL_SEC", 10))

# ----------- HTTP Server -----------
HOST = os.getenv("HOST", "0.0.0.0")
PORT = int(os.getenv("PORT", 5055))
APPLICATION_ROOT = os.getenv("APPLICATION_ROOT", "/")

# ----------- DASHBOARD_CACHE -----------
DASHBOARD_CACHE_TTL_MINUTES = int(os.getenv("DASHBOARD_CACHE_TTL_MINUTES", "30"))
DASHBOARD_CACHE_ENABLED = os.getenv("DASHBOARD_CACHE_ENABLED", "true").lower() == "true"

# ----------- Daily Collector -----------
COLLECTOR_ENABLED = os.getenv("COLLECTOR_ENABLED", "true").lower() == "true"
COLLECTOR_TIME = os.getenv("COLLECTOR_TIME", "00:05")
P1METERS_SENSOR_URL = os.getenv("P1METERS_SENSOR_URL", "http://10.1.1.48/api/v1/data")
WATER_SENSOR_URL = os.getenv("WATER_SENSOR_URL", "http://10.1.1.68/sensor/wasseruhr_anzeige")
GASMETER_SENSOR_URL = os.getenv("GASMETER_SENSOR_URL", "http://10.1.1.246/sensor/wug_gasz_hler_anzeige")
WARMWASSER_SENSOR_URL = os.getenv("WARMWASSER_SENSOR_URL", "http://10.1.1.59/sensor/heizung_warmwasser_anzeige")
COLLECTOR_DB_PICO = os.getenv("COLLECTOR_DB_PICO", str(PROJECT_ROOT.parent / "hc_pico" / "data" / "pv_data.db"))
COLLECTOR_DB_HWP1 = os.getenv("COLLECTOR_DB_HWP1", str(PROJECT_ROOT.parent / "hc_hwp1" / "data" / "energy.db"))
DISPLAYVALUES_CSV = os.getenv("DISPLAYVALUES_CSV", str(PROJECT_ROOT / "data" / "verbrauch_displayvalues.csv"))

# ----------- MQTT -----------
MQTT_BROKER = os.getenv("MQTT_BROKER", "10.1.1.119")
MQTT_PORT = int(os.getenv("MQTT_PORT", 1883))
MQTT_USER = os.getenv("MQTT_USER", "")
MQTT_PASS = os.getenv("MQTT_PASS", "")
HA_BASETOPIC = os.getenv("HA_BASETOPIC", "verbrauchsdaten")

# ----------- HA DISCOVERY -----------
HA_BASETOPIC = os.getenv("HA_BASETOPIC", "").strip()
HA_DISCOVERY = os.getenv("HA_DISCOVERY", "").strip()
HA_DISCOVERY_ON = bool(HA_DISCOVERY)

# ----------- Logging -----------
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
LOG_MODE = os.getenv("LOG_MODE", "console")
LOG_FILE = os.getenv("LOG_FILE", str(PROJECT_ROOT / "logs" / "verbrauchsdaten.log"))
LOG_MAX_BYTES = int(os.getenv("LOG_MAX_BYTES", 1_000_000))
LOG_BACKUP_COUNT = int(os.getenv("LOG_BACKUP_COUNT", 3))

# ----------- Home Assistant Webhook -----------
HA_WEBHOOK_URL = os.getenv("HA_WEBHOOK_URL", "")
HA_WEBHOOK_ID = os.getenv("HA_WEBHOOK_ID", "")

# ----------- KPI Dashboard -----------
KPI_APP_ID = os.getenv("KPI_APP_ID", "hc_vbda")
KPI_APP_NAME = os.getenv("KPI_APP_NAME", "Verbrauchsdaten")
KPI_ICON = os.getenv("KPI_ICON", "bolt")
KPI_URL = os.getenv("KPI_URL", "http://nuc:5055")

# ----------- Datumsformate -----------
_DATEFORMAT = "%Y-%m-%d %H:%M:%S"
_DATEFORMAT_TS = "%Y-%m-%dT%H:%M:%S"


def getTimestamp() -> str:
    return datetime.now().strftime(_DATEFORMAT_TS)


def getDate() -> str:
    return datetime.now().strftime(_DATEFORMAT)
