# 📊 home-verbrauchsdaten (hc_vbda)

[![Version](https://img.shields.io/badge/version-1.0.0-blue.svg)](https://github.com/zibous/hc_vbda/releases)
[![License](https://img.shields.io/badge/license-Open%20Source-green.svg)](https://github.com/zibous/hc_vbda)
[![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=fff)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-009485.svg?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![Docker](https://img.shields.io/badge/Docker-2496ED?logo=docker&logoColor=fff)](https://hub.docker.com)
[![MQTT](https://img.shields.io/badge/MQTT-660066?logo=mqtt&logoColor=fff)](https://mqtt.org)
[![Home Assistant](https://img.shields.io/badge/Home%20Assistant-18BCF2?logo=homeassistant&logoColor=fff)](https://www.home-assistant.io)
[![ESPHome](https://img.shields.io/badge/ESPHome-000?logo=esphome&logoColor=fff)](https://esphome.io)
[![SQLite](https://img.shields.io/badge/SQLite-%2307405e.svg?logo=sqlite&logoColor=white)](https://sqlite.org)
[![Chart.js](https://img.shields.io/badge/Chart.js-FF6384?logo=chartdotjs&logoColor=fff)](https://www.chartjs.org)
[![Jinja2](https://img.shields.io/badge/Jinja2-B41717?logo=jinja&logoColor=fff)](https://jinja.palletsprojects.com)
[![YAML](https://img.shields.io/badge/YAML-CB171E?logo=yaml&logoColor=fff)](#)
[![JavaScript](https://img.shields.io/badge/JavaScript-F7DF1E?logo=javascript&logoColor=000)](#)
[![CSS](https://img.shields.io/badge/CSS-639?logo=css&logoColor=fff)](#)
[![Bash](https://img.shields.io/badge/Bash-4EAA25?logo=gnubash&logoColor=fff)](#)
[![Support author](https://img.shields.io/badge/buy%20me%20a%20coffee-orange.svg)](https://www.buymeacoff.ee/zibous)

Energie- und Verbrauchsdaten Dashboard mit automatischem Zählerstand-Collector.
Erfasst Strom, Gas, Wasser, PV – berechnet Kosten und Trends, publiziert via MQTT/Webhook an Home Assistant.

![Screenshot der Anwendung](./docs/vbda.png)

## Architektur

```
┌─────────────────────────────────────────────────────────────────────┐
│                          app/main.py                                │
│                      FastAPI + Lifespan                             │
└──────────────────────────────┬──────────────────────────────────────┘
                               │
        ┌──────────────────────┼──────────────────────┐
        │                      │                      │
        ▼                      ▼                      ▼
┌──────────────┐      ┌──────────────┐       ┌──────────────┐
│   Startup    │      │  API Routes  │       │   Frontend   │
└──────┬───────┘      └──────┬───────┘       └──────────────┘
       │                     │
┌──────┴───────┐             ├── /api/health
│ import_csv   │             ├── /api/dashboarddata
│ (Initial)    │             ├── /api/range?from&to
├──────────────┤             ├── /api/comparison
│ start_       │             ├── /api/collector/monthly
│ watcher      │             ├── /api/collector/run
│ (CSV Polling)│             ├── /api/collector/backfill
├──────────────┤             ├── /api/collector/export.csv
│ start_       │             └── /api/kpidata
│ collector    │
│ (Scheduler)  │
├──────────────┤
│ MQTT/HA      │
│ Discovery    │
└──────────────┘

                    ┌─────────── Datenfluss ───────────┐
                    │                                  │
    ┌───────────────┼───────────────┐                  │
    │               │               │                  │
    ▼               ▼               ▼                  ▼
┌────────┐   ┌───────────┐   ┌───────────┐    ┌────────────┐
│Sensoren│   │ hc_pico DB│   │ hc_hwp1 DB│    │ costs.yaml │
│(direkt)│   │ (PV kWh)  │   │(Tagesverbr│    │(Preise/Jahr│
└───┬────┘   └─────┬─────┘   └─────┬─────┘    └─────┬──────┘
    │               │               │                 │
    └───────────────┴───────┬───────┘                 │
                            ▼                         │
                ┌──────────────────────┐              │
                │   SQLite DB          │              │
                │   ├── verbrauch      │◀─── CSV      │
                │   └── meter_readings │              │
                └───────────┬──────────┘              │
                            │                         │
                            ▼                         ▼
                ┌──────────────────────────────────────┐
                │     Kostenberechnung (on-the-fly)    │
                │   Verbrauch [DB] × Preis [YAML] = €  │
                └──────────────────────────────────────┘
```

## Collector (Zählerstand-Sammler)

Der Collector liest **täglich um 00:05** die echten Zähler-Displaywerte direkt von den Sensoren und speichert sie in `meter_readings`. Daraus wird der Monatsverbrauch als Differenz berechnet.

### Datenquellen

| Quelle | Gerät/URL | Wert |
|--------|-----------|------|
| Strom (Bezug) | P1 Meter `http://10.1.1.48/api/v1/data` | `total_power_import_kwh` |
| Strom (Einsp.) | P1 Meter `http://10.1.1.48/api/v1/data` | `total_power_export_kwh` |
| PV | hc_pico DB (read-only) | `pv_readings.total_energy` |
| Gas | ESPHome `http://10.1.1.246/sensor/wug_gasz_hler_anzeige` | `value` |
| Wasser | ESPHome `http://10.1.1.68/sensor/wasseruhr_anzeige` | `value` |
| Warmwasser | ESPHome `http://10.1.1.59/sensor/heizung_warmwasser_anzeige` | `value` |

### Ablauf

```
Täglich 00:05:
  1. Sensor-Zählerstände abfragen (echte Displaywerte)
  2. Tagesverbrauch aus hc_hwp1 daily_summary lesen
  3. Speichern in meter_readings (unter gestrigem Datum)
  4. Vorläufiger Monatsabschluss → verbrauch-Tabelle aktualisieren
  5. Webhook an Home Assistant senden
```

### Monatsabschluss-Logik

```
Verbrauch = Letzter Zählerstand IM Monat − Letzter Zählerstand VOR dem Monat
```

Beispiel Juli 2026:
- **End:** Letzter Eintrag in `meter_readings` zwischen 01.07. und 31.07. (= heutiger Sensor-Wert)
- **Start:** Letzter Eintrag in `meter_readings` mit Datum ≤ 30.06. (= Sensor-Wert vom 30.6.)
- **Verbrauch:** End − Start

Der vorläufige Abschluss wird **jede Nacht** aktualisiert – der Wert wächst mit bis Monatsende.

### Ausfallsicherheit

Wenn ein Sensor um 00:05 nicht erreichbar ist:

1. **Sensor liefert NULL** → wird als `None` in `meter_readings` gespeichert
2. **Monatsabschluss:** `safe_diff(end, start)` prüft ob End- ODER Start-Wert NULL ist
   - Wenn NULL → gibt 0 zurück
   - 0 triggert den SQL-Schutz: `CASE WHEN excluded > 0 THEN excluded ELSE verbrauch.Feld END`
   - **Bestehender Wert in `verbrauch` bleibt unverändert**
3. **Nächste Nacht:** Sensor ist wieder da → neuer Wert wird geschrieben → Monatsabschluss rechnet korrekt

Worst Case: Sensor ist den ganzen Monat offline → Feld bleibt auf dem Vormonatswert (oder 0 bei Neuanlage). Sobald der Sensor wieder kommt, wird am nächsten Tag nachgerechnet.

| Situation | Verhalten |
|-----------|-----------|
| Sensor 1 Nacht offline | Nächste Nacht holt nach, kein Datenverlust |
| Sensor mehrere Tage offline | Monatsabschluss nutzt letzten bekannten Stand |
| Zählerwechsel (neg. Differenz > 10) | Neuer Stand = Verbrauch seit Einbau |
| Rundungsfehler (neg. Differenz < 10) | Wird ignoriert (= 0) |
| Bestehende CSV-Daten | Werden nie mit 0 überschrieben |

### Historie

- **Bis Mai 2026:** Monatswerte aus `verbrauchsdaten.csv` (manuell gepflegt)
- **Monats-Zählerstände:** Einmaliger Import aus `data/verbrauch_displayvalues.csv`
- **Ab Juni 2026:** Automatisch via Collector (Sensoren direkt)

### Makefile-Befehle

```bash
make collect          # Sensoren jetzt abfragen + vorläufiger Monatsabschluss
make collect-date DATE=2026-07-01  # Backfill für ein Datum
make backfill-all     # Tagesverbräuche seit 2021 nachholen
make backfill FROM=2026-01-01 TO=2026-06-30  # Bestimmter Zeitraum
make close-month YEAR=2026 MONTH=7  # Monatsabschluss manuell
```

## Datenbank-Schema

### Tabelle `verbrauch` (Monatswerte)

| Spalte | Bedeutung | Einheit |
|--------|-----------|---------|
| Tagstrom | Strombezug (= Bezug gesamt seit neuem Zähler) | kWh |
| Nachtstrom | NT-Tarif (seit 06/2026 = 0, neuer Zähler) | kWh |
| Photovoltaik | PV-Erzeugung | kWh |
| Strombezug | Gesamtbezug (HT + NT) | kWh |
| Einspeisung | Netzeinspeisung | kWh |
| Gas | Gasverbrauch | m³ |
| Wasser | Wasserverbrauch | m³ |
| Warmwasser | Warmwasserverbrauch | m³ |

### Tabelle `meter_readings` (Tages-Zählerstände)

| Spalte | Bedeutung |
|--------|-----------|
| date | Datum (YYYY-MM-DD) |
| ht_total | Strom-Bezug Zählerstand (kWh) |
| nt_total | NT-Zählerstand (kWh) |
| einsp_total | Einspeisung-Zählerstand (kWh) |
| pv_total | PV-Gesamtertrag Zählerstand (kWh) |
| bezug_day | Tagesverbrauch Bezug (kWh) |
| einsp_day | Tagesverbrauch Einspeisung (kWh) |
| gas_total | Gas-Zählerstand (m³) |
| wasser_total | Wasser-Zählerstand (m³) |
| warmwasser_total | Warmwasser-Zählerstand (m³) |
| source | Herkunft: sensor / csv / backfill / pv_calc |

## Kostenberechnung

Kosten werden **on-the-fly** aus `config/costs.yaml` berechnet:

```
Strom-Kosten    = Bezug × SE [€/kWh]
Einspeisung     = Einspeisung × EP [€/kWh]
Gas-Kosten      = Gas × GAS [€/m³]
Wasser-Kosten   = Wasser × WASSER [€/m³]
Netto           = Strom − Einspeisung + Gas + Wasser
```

Gas-Periodenlogik: Abrechnungsperiode 01.09.–31.08. des Folgejahres.

## Webhook-Events

Der Collector einen Events an Home Assistant:

### `collector_daily` (jede Nacht)
```json
{
  "event": "collector_data",
  "date": "2026-07-02",
  "year": 2026,
  "month": 7,
  "is_eom": true,
  "meter_readings": {
    "bezug_kwh": 257.3,
    "einspeisung_kwh": 296.7,
    "pv_kwh": 51651.0,
    "gas_m3": 32427.1,
    "wasser_m3": 175.98,
    "warmwasser_m3": 129.31
  },
  "consumption": {
    "bezug_kwh": 5.6,
    "einspeisung_kwh": 0.2,
    "pv_kwh": 0,
    "gas_m3": 0,
    "wasser_m3": 0,
    "warmwasser_m3": 0
  }
}
```

HA-Integration: siehe `docs/ha_automation_collector.yaml`

## API Endpoints

| Endpoint | Beschreibung |
|----------|-------------|
| `GET /` | Dashboard (HTML) |
| `GET /api/health` | Health Check |
| `GET /api/appstatus` | Status für Übersichtsdashboard |
| `GET /api/kpidata` | KPI für zentrales Dashboard |
| `GET /api/dashboarddata` | Aggregierte Daten (cached) |
| `GET /api/years` | Verfügbare Jahre |
| `GET /api/year/{jahr}` | Monatsdaten + Kosten |
| `GET /api/range?from=YYYY-MM&to=YYYY-MM` | Zeitraum-Abfrage |
| `GET /api/comparison` | Jahresvergleich mit Kosten |
| `GET /api/compare/{jahr}` | Zwei-Jahres-Vergleich |
| `GET /api/latest` | Letzter Monat |
| `GET /api/trend/{jahr}` | Trendlinien + Prognose |
| `GET /api/longterm` | Langzeittrend |
| `GET /api/costs` | Preisentwicklung |
| `GET /api/collector/readings` | Tages-Zählerstände |
| `GET /api/collector/monthly?year=` | Monats-Zählerstände + Verbrauch |
| `GET /api/collector/export.csv?year=` | CSV-Download Zählerstände |
| `POST /api/collector/run` | Sensoren jetzt abfragen |
| `POST /api/collector/backfill?from=&to=` | Zeitraum nachholen |
| `POST /api/collector/close-month?year=&month=` | Monatsabschluss manuell |
| `POST /api/collector/import-csv` | Displayvalues CSV importieren |

## Projektstruktur

```
hc_vbda/
├── app/
│   ├── main.py                     # FastAPI Entry Point + Lifespan
│   ├── core/
│   │   ├── config.py               # Konfiguration (.env)
│   │   ├── cache_registry.py       # Dashboard Cache
│   │   ├── logging.py              # Logger
│   │   ├── mqtt.py                 # MQTT Client
│   │   └── webhook.py              # HA Webhook
│   ├── api/routes/
│   │   ├── health.py               # /api/health
│   │   ├── appstatus.py            # /api/appstatus
│   │   ├── kpi.py                  # /api/kpidata
│   │   ├── data.py                 # Alle Daten-Endpoints
│   │   └── collector.py            # Collector API-Endpoints
│   ├── schemas/
│   │   └── kpi.py                  # KPI Pydantic Models
│   └── services/
│       ├── database.py             # SQLite (Import + Queries)
│       ├── costs.py                # Kostenberechnung
│       ├── dashboard.py            # Dashboard Aggregation + Cache
│       ├── kpi_service.py          # KPI-Daten Aggregation
│       ├── ha_publisher.py         # MQTT HA Discovery + Publish
│       ├── trend.py                # Trendanalyse + Prognose
│       ├── watcher.py              # CSV Import File Watcher
│       └── collector/              # Zählerstand-Collector
│           ├── __init__.py         # Public API
│           ├── config.py           # Sensor-URLs, DB-Pfade
│           ├── db.py               # DB-Schema meter_readings
│           ├── sensors.py          # Sensor-Abfragen (P1, ESPHome, DBs)
│           ├── csv_import.py       # Import verbrauch_displayvalues.csv
│           ├── month_closing.py    # Monatsabschluss-Berechnung
│           ├── core.py             # collect_today(), backfill_range()
│           └── scheduler.py        # start_collector(), Timer-Loop
├── config/
│   ├── costs.yaml                  # Energiepreise pro Jahr
│   └── sensors.yaml                # MQTT Sensor-Definitionen
├── data/
│   ├── database.db                 # SQLite DB (verbrauch + meter_readings)
│   ├── verbrauchsdaten.csv         # Hauptdaten (Tab-separiert)
│   ├── verbrauch_displayvalues.csv # Historische Zählerstände (einmaliger Import)
│   └── import/                     # Watcher-Verzeichnis
│       └── done/                   # Verarbeitete Dateien
├── frontend/
│   ├── index.html                  # Dashboard Template (Jinja2)
│   └── static/js/                  # ES Modules (main, month-view, year-view, api, ...)
├── scripts/
│   ├── setup_collector.sh          # Einmaliges Setup-Script
│   └── import_pv_stands.py         # PV-Zählerstand-Historie berechnen
├── docs/
│   └── ha_automation_collector.yaml # HA Webhook-Sensors + Automation
├── .env
├── Dockerfile
├── docker-compose.yml
├── Makefile
└── requirements.txt
```

## Konfiguration (.env)

```env
APP_NAME=home-verbrauchsdaten
APP_VERSION=2.2.0
PORT=5055

# Daten
DB_PATH=data/database.db
CSV_PATH=data/verbrauchsdaten.csv
COSTS_YAML=config/costs.yaml
IMPORT_DIR=data/import
IMPORT_POLL_SEC=10

# Collector (Zählerstand-Sensor-Abfrage)
COLLECTOR_ENABLED=true
COLLECTOR_TIME=00:05
P1METERS_SENSOR_URL=http://10.1.1.48/api/v1/data
WATER_SENSOR_URL=http://10.1.1.68/sensor/wasseruhr_anzeige
GASMETER_SENSOR_URL=http://10.1.1.246/sensor/wug_gasz_hler_anzeige
WARMWASSER_SENSOR_URL=http://10.1.1.59/sensor/heizung_warmwasser_anzeige
COLLECTOR_DB_PICO=/app_data/hc_pico/data/pv_data.db
COLLECTOR_DB_HWP1=/app_data/hc_hwp1/data/energy.db
DISPLAYVALUES_CSV=data/verbrauch_displayvalues.csv

# MQTT
MQTT_BROKER=10.1.1.119
MQTT_PORT=1883
HA_BASETOPIC=verbrauchsdaten
HA_DISCOVERY=homeassistant

# Webhook
HA_WEBHOOK_URL=http://10.1.1.217:8123
HA_WEBHOOK_ID=verbrauchsdaten

# KPI
KPI_APP_ID=hc_vbda
KPI_APP_NAME=Verbrauchsdaten
KPI_ICON=bolt
KPI_URL=http://nuc:5055
```

## Docker

```bash
docker compose up --build     # Build + Start
docker compose up -d          # Detached
docker compose logs -f        # Logs
```

Port: **5050** (extern) → **5055** (intern)

Volumes (read-only für Collector):
- `../hc_pico/data:/app_data/hc_pico/data:ro`
- `../hc_hwp1/data:/app_data/hc_hwp1/data:ro`

## Makefile

```bash
make dev            # Lokal mit auto-reload
make run            # Lokal ohne reload
make build          # Docker Image bauen
make rebuild        # Rebuild + Restart (no-cache)
make up / down      # Docker starten/stoppen
make health         # Health Check
make collect        # Sensoren jetzt abfragen
make collect-date DATE=2026-07-01
make backfill-all   # Alle Tagesverbräuche nachholen
make close-month YEAR=2026 MONTH=7
make jsbuild        # Frontend JS/CSS bundlen
make clean          # Cache aufräumen
```

## Ersteinrichtung

```bash
bash scripts/setup_collector.sh
```

Oder manuell:
1. `make rebuild`
2. CSV re-import: `cp data/import/done/verbrauchsdaten.csv data/import/`
3. PV-Historie: `python3 scripts/import_pv_stands.py`
4. Test: `make collect`

> [!IMPORTANT]
> **Lizenz & Kommerzielle Nutzung (Commercial Use)**
> Dieses Projekt ist für die **private, nicht-kommerzielle Nutzung** sowie für Fehlerkorrekturen (Pull Requests) völlig kostenlos. 
> 
> 🚫 **Eine kommerzielle Nutzung ist strikt untersagt.** 
> Wenn Sie diesen Code geschäftlich, in einem Unternehmen oder für ein monetarisiertes Projekt nutzen möchten, benötigen Sie eine separate Lizenz.
> 
> 📧 **Kontakt für kommerzielle Lizenzen:** peter.siebler@gmail.com