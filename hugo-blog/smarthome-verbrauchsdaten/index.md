---
title: "⚡ Energie- und Verbrauchsdaten Dashboard – Strom, Gas, Wasser, PV unter einem Dach"
date: 2026-07-02T18:00:00
description: "Zentrale Verbrauchserfassung für Strom, Gas, Wasser, Warmwasser und Photovoltaik – mit automatischem Collector, Kostenberechnung und Langzeit-Trendanalyse."
type: "post"
draft: false
image: "posts/smarthome-verbrauchsdaten/vbda.png"
author: "Peter Siebler"
snap_gallery: true
gallery: true
categories:
  - "Smarthome"
tags: ["docker", "python", "fastapi", "esphome", "mqtt", "homeassistant", "dashboard"]
---

[![Github Project](https://img.shields.io/badge/Project-GitHub-yellow.svg)](https://github.com/zibous/hc_vbda)
[![Support author](https://img.shields.io/badge/buy%20me%20a%20coffee-orange.svg)](https://www.buymeacoff.ee/zibous)
[![License](https://img.shields.io/badge/license-Open%20Source-green.svg)](https://opensource.org)
![Python](https://img.shields.io/badge/Python-3.12-blue.svg)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688.svg)


## Daten aller Verbraucher, ein Dashboard – der Gesamtüberblick

Was kostet der Haushalt pro Monat an Energie? Wie entwickelt sich der Verbrauch über die Jahre? Lohnt sich die PV-Anlage? Diese Fragen beantwortet **hc_vbda** – ein zentrales Dashboard, das alle Medien-Zähler zusammenführt: Strom (Bezug + Einspeisung), Photovoltaik, Gas, Wasser und Warmwasser. Mit historischen Daten seit 2011 und einem automatischen Zählerstand-Collector entsteht eine lückenlose Verbrauchs- und Kostenchronik.

<!--more-->

## Die Ausgangslage

In einem Haus mit Gasheizung, PV-Anlage und mehreren digitalen Zählern gibt es viele Datenquellen, die einzeln bereits erfasst werden. Was fehlt, ist die **Gesamtschau**:

- Der P1-Meter am Stromzähler kennt Bezug und Einspeisung
- Der Wechselrichter kennt den PV-Ertrag
- ESP32-Sensoren kennen Gas, Wasser und Warmwasser
- Die Energieversorger-Abrechnungen kommen einmal im Jahr

**hc_vbda** konsolidiert all diese Daten in einer SQLite-Datenbank, berechnet die monatlichen Kosten und stellt alles in einem Web-Dashboard mit Jahresvergleichen und Trendanalysen dar.

---

### Verwendete Geräte
{{< devicelist "verbrauschsmessung" "240" >}}

---

## 🏗️ Architektur & Datenfluss

Die Anwendung hat drei Standbeine: den **Collector** (nächtliche Sensor-Abfrage), den **CSV-Watcher** (historische Daten) und die **API** mit Dashboard.

```text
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
┌──────┴───────┐             ├── /api/dashboarddata
│ import_csv   │             ├── /api/year/{jahr}
│ (Initial)    │             ├── /api/range?from&to
├──────────────┤             ├── /api/comparison
│ start_       │             ├── /api/trend/{jahr}
│ watcher      │             ├── /api/collector/monthly
│ (CSV Polling)│             ├── /api/collector/run
├──────────────┤             ├── /api/collector/backfill
│ start_       │             ├── /api/collector/export.csv
│ collector    │             └── /api/kpidata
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

---

## 📡 Der Collector – Automatische Zählerstand-Erfassung

Das Herzstück der Anwendung ist der **Collector**: Ein Scheduler, der jede Nacht um 00:05 die echten Zähler-Displaywerte direkt von den Sensoren abliest.

### Datenquellen

| Quelle | Gerät / API | Wert |
|--------|-------------|------|
| **Strom (Bezug)** | P1 Meter (HomeWizard) | `total_power_import_kwh` |
| **Strom (Einspeisung)** | P1 Meter (HomeWizard) | `total_power_export_kwh` |
| **Photovoltaik** | hc_pico SQLite DB (read-only) | `pv_readings.total_energy` |
| **Gas** | ESPHome ESP32 (optischer Sensor) | Balgengaszähler-Stand |
| **Wasser** | ESPHome ESP32 (Impulsgeber) | Wasseruhr-Stand |
| **Warmwasser** | ESPHome ESP32 (Impulsgeber) | WW-Zähler-Stand |

### Der nächtliche Ablauf

```text
00:05 Uhr:
  1. HTTP-Abfrage aller 6 Sensor-Endpunkte
  2. Tagesverbrauch aus hc_hwp1 DB lesen (Bezug/Einspeisung)
  3. Zählerstand + Tagesverbrauch in meter_readings speichern
  4. Vorläufiger Monatsabschluss → verbrauch-Tabelle aktualisieren
  5. Webhook an Home Assistant senden
```

### Die Monatsabschluss-Logik

Der Monatsverbrauch berechnet sich als **Differenz zweier Zählerstände**:

```
Verbrauch Juli = Zählerstand 31.07. − Zählerstand 30.06.
```

Das Besondere: Der Abschluss wird **jede Nacht** vorläufig berechnet und aktualisiert. Am Monatsende ist der Wert dann final. So sieht man im Dashboard immer den aktuellen Zwischenstand.

### Ausfallsicherheit

Was passiert, wenn ein Sensor offline ist?

| Situation | Verhalten |
|-----------|-----------|
| Sensor 1 Nacht offline | Nächste Nacht holt nach, kein Datenverlust |
| Sensor mehrere Tage offline | Monatsabschluss nutzt letzten bekannten Stand |
| Zählerwechsel (neg. Differenz > 10) | Neuer Stand = Verbrauch seit Einbau |
| Bestehende Daten | Werden nie mit 0 überschrieben (SQL-Schutz) |

---

## 💰 Kostenberechnung – 14 Jahre Preisentwicklung

Die Verbrauchskosten werden **on-the-fly** aus `config/costs.yaml` berechnet. Die Datei enthält die realen Tarife seit 2011:

```yaml
2025:
  se: 0.23        # Strompreis Bezug (€/kWh)
  ep: 0.09        # Einspeisevergütung (€/kWh)
  gas: 1.26       # Gaspreis (€/m³)
  wasser: 6.97    # Wasserpreis (€/m³)
```

**Besonderheit Gas**: Der Gas-Abrechnungszeitraum läuft von September bis August. Die Kostenberechnung berücksichtigt das automatisch:
- Monat ≥ September → Gas-Preis des aktuellen Jahres
- Monat < September → Gas-Preis des Vorjahres

### 🧮 Kostenberechnung

* **1. Stromkosten:**
  `Strombezug` × `Preis` − `Einspeisung` × `Vergütung`
* **2. Gaskosten:**
  `Gasverbrauch` × `Gaspreis`
* **3. Wasserkosten:**
  `Wasserverbrauch` × `Wasserkosten`
* =====================================================
*  **Netto-Gesamtkosten** = Stromkosten + Gaskosten + Wasserkosten

<br/>

Die PV-Einspeisung wird direkt gegengerechnet – so sieht man sofort, was die PV-Anlage tatsächlich spart.

---

## 🖥️ Web Dashboard

Das Dashboard bietet mehrere Ansichten für unterschiedliche Fragestellungen:

### Monatsansicht
- Balkendiagramm mit allen Medien (Strom, Gas, Wasser, PV)
- Kosten pro Monat und Medium
- Vergleich mit Vorjahr

### Jahresvergleich
- Zwei Jahre nebeneinander (z.B. 2025 vs. 2024)
- Prozentuale Veränderung pro Medium
- Gesamtkosten-Delta

### Trendanalyse
- Langzeittrend über alle verfügbaren Jahre
- Trendlinien mit linearer Regression
- Prognose für das laufende Jahr

### Kostenentwicklung
- Preisentwicklung aller Tarife seit 2011
- Visualisierung der Energiekrise 2022/2023 (Gas-Preis verdoppelt)

### KPI-Cards
- Monatlicher Gesamtverbrauch + Kosten
- PV-Eigenverbrauchsquote
- Vergleich zum Vormonat / Vorjahr

---

## 📊 Historie – Daten seit 2011

Die Datenbank enthält Monatswerte seit 2011 – über 14 Jahre Verbrauchshistorie:

| Zeitraum | Datenquelle | Granularität |
|----------|-------------|--------------|
| 2011–2025 | Manuell gepflegte CSV | Monat |
| Ab Juni 2026 | Automatischer Collector | Tag (Zählerstand) |

Der Übergang von manueller zu automatischer Erfassung ist nahtlos: Beide Quellen schreiben in dieselbe `verbrauch`-Tabelle.

### Datenbank-Schema

**Monatswerte** (`verbrauch`):
- Tagstrom, Nachtstrom, PV, Strombezug, Einspeisung (kWh)
- Gas (m³), Wasser (m³), Warmwasser (m³)

**Tages-Zählerstände** (`meter_readings`):
- Absolute Zählerstände aller 6 Quellen
- Tagesverbrauch Bezug + Einspeisung
- Quelle (sensor / csv / backfill / pv_calc)

---

## 🔗 Home Assistant Integration

### MQTT Auto-Discovery

Bei App-Start werden alle relevanten Sensoren in Home Assistant registriert:
- Monatlicher Stromverbrauch, Gas, Wasser
- PV-Ertrag und Einspeisung
- Berechnete Kosten

### Webhook-Events

Der Collector sendet jede Nacht einen strukturierten Event:

```json
{
  "event": "collector_data",
  "date": "2026-07-08",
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
    "einspeisung_kwh": 12.2
  }
}
```

Damit lassen sich in HA Automationen bauen:
- Tägliche Verbrauchs-Zusammenfassung per Push
- Warnung bei ungewöhnlich hohem Verbrauch
- Monatsabschluss automatisch in Google Sheets eintragen

---

## 📡 REST API

Eine umfangreiche API macht die Daten für beliebige Integrationen verfügbar:

| Endpoint | Beschreibung |
|----------|--------------|
| `GET /api/dashboarddata` | Alle aggregierten Daten (cached) |
| `GET /api/year/{jahr}` | Monatsdaten + Kosten eines Jahres |
| `GET /api/range?from=&to=` | Flexibler Zeitraum |
| `GET /api/comparison` | Jahresvergleich mit Kosten |
| `GET /api/trend/{jahr}` | Trendlinien + Prognose |
| `GET /api/longterm` | Langzeittrend (alle Jahre) |
| `GET /api/costs` | Preisentwicklung |
| `GET /api/collector/monthly` | Monats-Zählerstände + Verbrauch |
| `GET /api/collector/export.csv` | CSV-Download |
| `POST /api/collector/run` | Sensoren sofort abfragen |
| `POST /api/collector/backfill` | Fehlende Tage nachholen |
| `GET /api/kpidata` | KPI für Übersichts-Dashboard |

---

## ⚙️ Installation & Konfiguration

### Docker (empfohlen)

```bash
git clone <repo-url> hc_vbda
cd hc_vbda
cp .env.example .env
nano .env                    # Sensor-URLs + MQTT setzen
make build && make up
# → Dashboard: http://localhost:5050
```

### Ersteinrichtung

```bash
bash scripts/setup_collector.sh
# Oder manuell:
make rebuild
make collect                 # Erster Sensor-Test
```

### Wichtige Umgebungsvariablen

| Variable | Beschreibung |
|----------|--------------|
| `COLLECTOR_ENABLED` | Automatische Collector-Abfrage (true/false) |
| `COLLECTOR_TIME` | Uhrzeit der täglichen Abfrage (Default: 00:05) |
| `P1METERS_SENSOR_URL` | HomeWizard P1 Meter API |
| `WATER_SENSOR_URL` | ESPHome Wasseruhr |
| `GASMETER_SENSOR_URL` | ESPHome Gaszähler |
| `WARMWASSER_SENSOR_URL` | ESPHome Warmwasser |
| `COLLECTOR_DB_PICO` | Pfad zur PV-Datenbank (read-only) |
| `COLLECTOR_DB_HWP1` | Pfad zur Energie-DB (read-only) |
| `COSTS_YAML` | Pfad zur Tarif-Konfiguration |

---

## 🛠️ Technologie-Stack

| Komponente | Technologie |
|------------|-------------|
| **Backend** | Python 3.12, FastAPI, Pydantic Settings |
| **Datenbank** | SQLite (Monatswerte + Tages-Zählerstände) |
| **Frontend** | Jinja2 Template, ES-Module, Chart.js |
| **Sensoren** | HomeWizard P1, ESPHome (ESP32), SQLite DBs |
| **Scheduler** | Python threading.Timer (täglich 00:05) |
| **Integration** | MQTT Discovery, HA Webhooks |
| **Deployment** | Docker Compose mit Read-Only Volumes |

---

## 💡 Erkenntnisse aus 14 Jahren Daten

Mit einer so langen Zeitreihe lassen sich interessante Muster erkennen:

- **Gaspreis-Schock 2022/23**: Der Gaspreis verdoppelte sich von 0,63 auf 1,31 €/m³ – die Heizkosten sprangen um über 50%
- **PV lohnt sich**: Seit Installation der PV-Anlage (2013) wurden über 50.000 kWh erzeugt – die Einspeisevergütung hat sich durch sinkende Tarife allerdings halbiert
- **Wasserverbrauch stabil**: Im Gegensatz zu Strom und Gas schwankt der Wasserverbrauch kaum (±5% pro Jahr)
- **Wintergas**: 80% des Jahres-Gasverbrauchs fällt in die 5 Monate November bis März
- **Strompreis-Achterbahn**: Von 0,10 €/kWh (2011) über 0,14 €/kWh (2015) auf 0,23 €/kWh (2025) – Tendenz steigend

---

## 🔧 CSV-Watcher – Legacy-Daten automatisch importieren

Für die Übergangszeit (oder als Fallback) überwacht ein File-Watcher das Verzeichnis `data/import/`. Wird dort eine CSV-Datei (Tab-separiert) abgelegt, wird sie automatisch importiert und nach `import/done/` verschoben.

Das erlaubt manuelles Nachpflegen einzelner Monate ohne Neustart der Anwendung.

<hr style="margin-bottom: 4rem">

### Dashboard & Jahresvergleich
{{< gallery >}}
  {{< image-dir >}}
{{< /gallery >}}

<hr style="margin-bottom: 4rem">

{{< notice tip >}}
  &raquo; **Gas-Tarif beachten**: Der Gas-Abrechnungszeitraum (September–August) weicht vom Kalenderjahr ab. Bei Tarifwechsel die `costs.yaml` zum 1. September aktualisieren.<br>
  &raquo; **Backfill bei Ausfall**: Mit `make backfill FROM=2026-01-01 TO=2026-06-30` können fehlende Tage nachgeholt werden – die Daten kommen aus den hc_pico und hc_hwp1 Datenbanken.<br>
  &raquo; **Monatsabschluss prüfen**: Der Endpoint `/api/collector/monthly` zeigt den aktuellen Stand – bei `consumption = 0` war vermutlich ein Sensor offline.<br>
  &raquo; **CSV als Backup**: Über `/api/collector/export.csv` lässt sich die Zählerstand-Tabelle als CSV exportieren – ideal für die Steuererklärung oder Nebenkostenabrechnung.<br>
{{< /notice >}}
