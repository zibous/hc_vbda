# TODO: Webhook Schema + HA Template Generator

## Ziel

Automatische Generierung von Home Assistant Template-Sensor YAML aus den tatsächlich gesendeten Webhook-Daten. Funktioniert für alle Apps (hc_vbda, hc_bosch, hc_pico, hc_waga, etc.).

## Aufgaben

### 1. Webhook Schema-Datei (automatisch)

Die `Webhook`-Klasse schreibt beim **ersten** `send()` eine Schema-Datei, wenn diese noch nicht existiert.

**Datei:** `docs/webhook_schema.json`

**Inhalt:**
```json
{
  "webhook_id": "verbrauchsdaten",
  "app_name": "home-verbrauchsdaten",
  "generated_at": "2026-07-03T00:05:01",
  "events": {
    "collector_data": {
      "fields": {
        "event": {"type": "str", "example": "collector_data"},
        "date": {"type": "str", "example": "2026-07-02"},
        "year": {"type": "int", "example": 2026},
        "month": {"type": "int", "example": 7},
        "is_eom": {"type": "bool", "example": false},
        "meter_readings.bezug_kwh": {"type": "float", "example": 257.3, "unit": "kWh"},
        "meter_readings.einspeisung_kwh": {"type": "float", "example": 296.7, "unit": "kWh"},
        "meter_readings.pv_kwh": {"type": "float", "example": 51651.0, "unit": "kWh"},
        "meter_readings.gas_m3": {"type": "float", "example": 32427.1, "unit": "m³"},
        "meter_readings.wasser_m3": {"type": "float", "example": 175.98, "unit": "m³"},
        "meter_readings.warmwasser_m3": {"type": "float", "example": 129.31, "unit": "m³"},
        "consumption.bezug_kwh": {"type": "float", "example": 5.6, "unit": "kWh"},
        "consumption.einspeisung_kwh": {"type": "float", "example": 0.2, "unit": "kWh"}
      }
    }
  }
}
```

**Logik in `_log_payload()`:**
- Prüfe ob `docs/webhook_schema.json` existiert
- Wenn nicht: Erstelle aus dem aktuellen Payload (Felder + Typen + Beispielwerte extrahieren)
- Wenn ja: Nichts tun (einmalig)
- Verschachtelte Objekte als Dot-Notation flatten (z.B. `meter_readings.bezug_kwh`)

### 2. Generator-Script

**Datei:** `scripts/create_ha_webhook.py`

**Liest:** `docs/webhook_schema.json`
**Erzeugt:** `docs/ha_webhook_template.yaml`

**Logik:**
- Für jedes Feld mit `unit` → HA Template Sensor erstellen
- `device_class` automatisch ableiten: kWh→energy, m³+gas→gas, m³+wasser→water
- `state_class` = total_increasing für Zählerstände, measurement für Verbrauch
- `unique_id` aus webhook_id + Feldname generieren
- Trigger = webhook mit der webhook_id

### 3. Makefile Target

```makefile
create-ha-webhook: ## Generiert HA Template YAML aus Webhook-Schema
	@python3 scripts/create_ha_webhook.py
	@echo "✅ docs/ha_webhook_template.yaml erstellt"
```

### 4. Für alle Apps ausrollen

Die Webhook-Klasse (mit Schema-Logging) ist in jeder App nahezu identisch. Änderungen:
- `hc_vbda/app/core/webhook.py`
- `hc_bosch/app/infrastructure/webhooks.py`
- `hc_pico/app/core/webhook.py`
- `hc_waga/core/webhooks.py`
- `hc_hwp1/app/core/webhook.py`
- `hc_scale/app/core/webhook.py`
- `hc_heat/lib/core/webhook.py`
- etc.

Alternativ: Shared Modul in `apps_v2/shared/` das alle Apps importieren.

## Erwartetes Ergebnis

```bash
# App starten → beim ersten Webhook wird Schema geschrieben
make up

# HA Template generieren
make create-ha-webhook

# Ausgabe:
# ✅ docs/ha_webhook_template.yaml erstellt
# Enthält 12 Sensors für webhook_id "verbrauchsdaten"

# Datei in HA einfügen
cat docs/ha_webhook_template.yaml
```

## Abgrenzung

- Die bestehende `docs/ha_automation_collector.yaml` wurde manuell erstellt
- Nach Umsetzung dieses Tasks wird sie durch die generierte Version ersetzt
- Das generierte YAML ist immer aktuell (basiert auf echten Daten)
