# home-verbrauchsdaten (hc_vbda)

Energie- und Verbrauchsdaten Dashboard. Erfasst Strom, Gas, Wasser aus CSV-Import,
berechnet Kosten und Trends, publiziert via MQTT an Home Assistant.

## App Flow

```
┌─────────────────────────────────────────────────────────────────┐
│                         app/main.py                             │
│                     FastAPI + Lifespan                          │
└────────────────────────────┬────────────────────────────────────┘
                             │
              ┌──────────────┼──────────────────┐
              │              │                  │
              ▼              ▼                  ▼
     ┌────────────┐  ┌─────────────┐   ┌─────────────┐
     │  Startup   │  │  API Routes │   │  Frontend   │
     └─────┬──────┘  └───────┬─────┘   └─────────────┘
           │                 │
     ┌─────┴──────┐          │
     │ import_csv  │         ├── /api/health
     │ (Initial)   │         ├── /api/appstatus
     ├─────────────┤         ├── /api/kpidata        ← KPI Dashboard
     │ start_      │         ├── /api/dashboarddata  ← Cached Aggregation
     │ watcher     │         ├── /api/year/{jahr}
     │ (Polling)   │         ├── /api/range?from&to
     ├─────────────┤         ├── /api/comparison
     │ MQTT/HA     │         ├── /api/trend/{jahr}
     │ Discovery   │         ├── /api/longterm
     └─────────────┘         └── /api/costs
                                      │
                    ┌─────────────────────────────────┐
                    │         Datenfluss              │
                    └─────────────────┬───────────────┘
                                      │
  ┌───────────────────────────────────┼────────────────────────────┐
  │                                   │                            │
  ▼                                   ▼                            ▼
┌──────────────┐            ┌──────────────────┐         ┌─────────────────┐
│  CSV Import  │            │   SQLite DB      │         │  costs.yaml     │
│  (Watcher)   │───────────▶│   verbrauch      │         │  (Preise/Jahr)  │
│              │  upsert    │   [Monatswerte]  │         └────────┬────────┘
└──────────────┘            └────────┬─────────┘                  │
                                     │                            │
                                     ▼                            ▼
                            ┌──────────────────────────────────────┐
                            │        Kostenberechnung              │
                            │        (on-the-fly pro Request)      │
                            │                                      │
                            │  Verbrauch [DB] × Preis [YAML] = €   │
                            └──────────────────────────────────────┘
```

## Datenquellen

Die App speichert **monatliche Verbrauchswerte** (Zählerstandsdifferenzen) in SQLite:

| Spalte | Bedeutung | Einheit |
|--------|-----------|---------|
| Tagstrom | Strombezug HT (Hochtarif) | kWh |
| Nachtstrom | Strombezug NT (Niedertarif) | kWh |
| Photovoltaik | PV-Erzeugung | kWh |
| Strombezug | Gesamtbezug (HT + NT) | kWh |
| Einspeisung | Netzeinspeisung | kWh |
| Gas | Gasverbrauch | m³ |
| Wasser | Wasserverbrauch | m³ |
| Warmwasser | Warmwasserverbrauch | m³ |

Import: Tab-separierte CSV → File-Watcher erkennt neue Dateien in `data/import/`,
importiert sie (Upsert auf `jahr + monat`) und verschiebt sie nach `data/import/done/`.

## Kostenberechnung

Kosten werden **nicht in der DB gespeichert**, sondern bei jedem API-Request
on-the-fly aus `config/costs.yaml` berechnet. Vorteil: Preisänderung → sofortige
Neuberechnung ohne Reimport.

### Formeln (`app/services/costs.py → calc_month_costs()`)

```
Strom-Kosten        = (Tagstrom + Nachtstrom) × SE      [€/kWh]
Einspeisung-Erlös   = Einspeisung × EP                  [€/kWh]
Netto-Strom         = Strom-Kosten − Einspeisung-Erlös
Gas-Kosten          = Gas [m³] × GAS                    [€/m³]
Wasser-Kosten       = Wasser [m³] × WASSER              [€/m³]
────────────────────────────────────────────────────────────────
Gesamt              = Netto-Strom + Gas-Kosten + Wasser-Kosten
```

### Gas-Periodenlogik

Gas wird nicht pro Kalenderjahr abgerechnet, sondern per **Abrechnungsperiode
01.09. – 31.08.** des Folgejahres:

```python
gas_preis = costs[jahr] if monat >= 9 else costs[jahr - 1]
```

### Preiskonfiguration (`config/costs.yaml`)

```yaml
2025:
  se: 0.23        # Strombezug €/kWh (Kalenderjahr)
  ep: 0.09        # Einspeisung €/kWh (Kalenderjahr)
  gas: 1.26       # Gas €/m³ (Sep 2025 – Aug 2026)
  wasser: 6.97    # Wasser €/m³ (Kalenderjahr)
```

> Bei einem Brennwert von ca. 10,19 kWh/m³ - 1.26 €/m³ ÷ 10.19 kWh/m³ ≈ 0.124 €/kWh


## Vergleich Warmwasser Gas vs. Strom

Ein elektrischer Durchlauferhitzer hat ~95% Wirkungsgrad, deine Gasheizung mit 
Speicher (Buderus + Geminox BS 150) liegt bei ca. 85–92% — inkl. Speicherverluste. 
Selbst mit dem schlechteren Wirkungsgrad bleibt Gas klar günstiger:

Gas effektiv:   0.124 / 0.90 ≈ 0.138 €/kWh (nutzbar)
Strom effektiv: 0.23  / 0.95 ≈ 0.242 €/kWh (nutzbar)

Gas-Warmwasser kostet dich also ca. 57% weniger als elektrisch. 
Solange die Gasheizung sowieso läuft (Standby-Verluste fallen eh an), 
ist Warmwasser über Gas die klare Wahl.

Anders wäre es nur mit einer Wärmepumpe (COP ~3): 0.23 / 3 ≈ 0.077 €/kWh,
das wäre nochmal günstiger als Gas.
 
## KPI-Endpoint

`GET /api/kpidata` liefert Daten für das zentrale Übersichts-Dashboard:

```json
{
  "app_id": "hc_vbda",
  "app_name": "Verbrauchsdaten",
  "icon": "bolt",
  "url": "http://nuc:5055",
  "status": "ok",
  "ts": "2026-06-05T14:00:00",
  "hero": {
    "value": 185,
    "unit": "€",
    "label": "Strom 1420 kWh · Gas 580 kWh · PV 2100 kWh"
  },
  "detail": "Letzter Monat: Mai 2026",
  "indicator": {
    "type": "sparkline",
    "values": [210, 195, 180, 165, 145, 185],
    "trend_pct": -8.5
  }
}
```

| Feld | Inhalt |
|------|--------|
| hero.value | Gesamtkosten letzter Monat (€) |
| hero.label | Jahressummen Strom/Gas/PV (kWh) |
| detail | Name des letzten erfassten Monats |
| indicator | Sparkline: monatliche Gesamtkosten laufendes Jahr |
| trend_pct | Veränderung vs. gleicher Monat Vorjahr (%) |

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
| `GET /api/costs` | Preisentwicklung aus costs.yaml |

## Projektstruktur

```
hc_vbda/
├── app/
│   ├── main.py                 # FastAPI Entry Point + Lifespan
│   ├── core/
│   │   ├── config.py           # Konfiguration (.env)
│   │   ├── cache_registry.py   # Dashboard Cache
│   │   ├── logging.py          # Logger
│   │   ├── mqtt.py             # MQTT Client
│   │   └── webhook.py          # HA Webhook
│   ├── api/routes/
│   │   ├── health.py           # /api/health
│   │   ├── appstatus.py        # /api/appstatus
│   │   ├── kpi.py              # /api/kpidata
│   │   └── data.py             # Alle Daten-Endpoints
│   ├── schemas/
│   │   └── kpi.py              # KPI Pydantic Models
│   └── services/
│       ├── database.py         # SQLite (Import + Queries)
│       ├── costs.py            # Kostenberechnung on-the-fly
│       ├── dashboard.py        # Dashboard Aggregation + Cache
│       ├── kpi_service.py      # KPI-Daten Aggregation
│       ├── ha_publisher.py     # MQTT HA Discovery + Publish
│       ├── trend.py            # Trendanalyse + Prognose
│       └── watcher.py          # CSV Import File Watcher
├── config/
│   ├── costs.yaml              # Energiepreise pro Jahr
│   └── sensors.yaml            # MQTT Sensor-Definitionen
├── data/
│   ├── database.db             # SQLite DB
│   ├── verbrauchsdaten.csv     # Hauptdaten (Tab-separiert)
│   └── import/                 # Watcher-Verzeichnis
│       └── done/               # Verarbeitete Dateien
├── frontend/
│   ├── index.html              # Dashboard Template
│   └── static/                 # JS, CSS, Assets
├── .env                        # Konfiguration
├── Dockerfile
├── docker-compose.yml
├── Makefile
├── requirements.txt
└── check.sh
```

## Konfiguration (.env)

```env
APP_NAME=home-verbrauchsdaten
APP_VERSION=2.1.0
PORT=5055
HOST=0.0.0.0

# Daten
DB_PATH=data/database.db
CSV_PATH=data/verbrauchsdaten.csv
COSTS_YAML=config/costs.yaml
IMPORT_DIR=data/import
IMPORT_POLL_SEC=10

# MQTT
MQTT_BROKER=10.1.1.119
MQTT_PORT=1883
HA_BASETOPIC=verbrauchsdaten
HA_DISCOVERY=homeassistant

# KPI
KPI_APP_ID=hc_vbda
KPI_APP_NAME=Verbrauchsdaten
KPI_ICON=bolt
KPI_URL=http://nuc:5055

# Logging
LOG_LEVEL=INFO
LOG_MODE=console
```

## Docker

```bash
docker compose up --build     # Build + Start
docker compose up -d          # Detached
docker compose logs -f        # Logs
```

Port: **5055** (intern + extern)

## Makefile

```bash
make dev        # Lokal mit auto-reload
make run        # Lokal ohne reload
make build      # Docker Image bauen
make up         # Docker starten
make down       # Docker stoppen
make health     # Health Check
make check      # Container-Diff prüfen
make clean      # Cache aufräumen
```
