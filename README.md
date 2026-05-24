# home-verbrauchsdaten (hc_vbda)

Energie- und Verbrauchsdaten Dashboard. Erfasst Strom, Gas, Wasser aus CSV-Import,
berechnet Kosten und Trends, publiziert via MQTT an Home Assistant.

## Features

- FastAPI REST API + Dashboard (Chart.js)
- SQLite Datenbank (Monatswerte seit 2013)
- CSV Import mit File Watcher
- MQTT Integration (Home Assistant Discovery)
- Kostenberechnung mit Gas-Periodenlogik (Sep–Aug)
- Trend- und Jahresprognose
- HA Webhook Notifications
- Dark/Light Theme mit Colorpicker

## Quick Start

```bash
source ../.venv/bin/activate
make install
make dev
```

Dashboard: http://10.1.1.119:5055/

## API Endpoints

| Endpoint | Beschreibung |
|----------|-------------|
| `GET /` | Dashboard (HTML) |
| `GET /api/health` | Health Check |
| `GET /api/appstatus` | Status für Übersichtsdashboard |
| `GET /api/years` | Verfügbare Jahre |
| `GET /api/year/{jahr}` | Monatsdaten + Kosten für ein Jahr |
| `GET /api/range?from=YYYY-MM&to=YYYY-MM` | Zeitraum-Abfrage |
| `GET /api/comparison` | Jahresvergleich |
| `GET /api/compare/{jahr}` | Zwei-Jahres-Vergleich |
| `GET /api/latest` | Letzter Monat |
| `GET /api/trend/{jahr}` | Trendlinien + Prognose |
| `GET /api/longterm` | Langzeittrend |
| `GET /api/costs` | Preisentwicklung |

## Projektstruktur

```
hc_vbda/
├── app/
│   ├── main.py              # FastAPI Entry Point
│   ├── core/
│   │   ├── config.py        # Konfiguration (.env)
│   │   ├── logging.py       # Logger
│   │   ├── mqtt.py          # MQTT + HA Discovery
│   │   └── webhook.py       # HA Webhook
│   ├── api/routes/
│   │   ├── health.py        # /api/health
│   │   ├── appstatus.py     # /api/appstatus
│   │   └── data.py          # Alle Daten-Endpoints
│   └── services/
│       ├── database.py      # SQLite
│       ├── costs.py         # Kostenberechnung
│       ├── trend.py         # Trendanalyse
│       └── watcher.py       # CSV Import Watcher
├── config/costs.yaml        # Energiepreise pro Jahr
├── data/
│   ├── database.db          # SQLite DB
│   ├── verbrauchsdaten.csv  # Hauptdaten
│   └── import/              # Watcher-Verzeichnis
├── frontend/index.html      # Dashboard UI
├── .env                     # Konfiguration
├── Dockerfile
├── docker-compose.yml
├── Makefile
├── requirements.txt
└── check.sh
```

## Konfiguration (.env)

```env
PORT=5055
MQTT_BROKER=10.1.1.119
DB_PATH=data/database.db
CSV_PATH=data/verbrauchsdaten.csv
COSTS_YAML=config/costs.yaml
LOG_LEVEL=INFO
```

## Makefile

```bash
make dev        # Lokal mit auto-reload
make run        # Lokal ohne reload
make build      # Docker Image
make up         # Docker starten
make down       # Docker stoppen
make health     # Health Check
make clean      # Cache aufräumen
```

## Code Quality

```bash
./check.sh          # Prüfen
./check.sh --fix    # Auto-Fix (Imports + Formatierung)
./check.sh --save   # Ergebnis in check_result.txt
```

## Migration von v1

Migriert aus `apps_v1/hc_vbda` (Flask → FastAPI). Keine Logik-Änderungen.
Port 5055 (v1 läuft auf 5050).
