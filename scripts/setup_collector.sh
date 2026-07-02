#!/bin/bash
# ═══════════════════════════════════════════════════════════════
# Setup Collector: Initialisiert den Collector von Grund auf.
# Einmalig ausführen nach dem ersten Deployment.
#
# Nutzung: cd /dockerapps/apps_v2/hc_vbda && bash scripts/setup_collector.sh
# ═══════════════════════════════════════════════════════════════

set -e
cd "$(dirname "$0")/.."

echo "═══════════════════════════════════════════════════════"
echo "  Collector Setup für hc_vbda"
echo "═══════════════════════════════════════════════════════"

# 1. Container stoppen
echo ""
echo "1️⃣  Container stoppen..."
docker compose down 2>/dev/null || true

# 2. Alte Tabellen löschen
echo ""
echo "2️⃣  Alte meter_readings Tabelle löschen..."
sqlite3 data/database.db "DROP TABLE IF EXISTS meter_readings; DROP TABLE IF EXISTS daily_readings; DROP TABLE IF EXISTS meter_resets;" 2>/dev/null || true
echo "   ✅ Tabellen gelöscht"

# 3. verbrauch-Tabelle wiederherstellen (CSV re-import)
echo ""
echo "3️⃣  verbrauch-Tabelle aus CSV wiederherstellen..."
if [ -f data/import/done/verbrauchsdaten.csv ]; then
    cp data/import/done/verbrauchsdaten.csv data/import/
    echo "   ✅ CSV nach data/import/ kopiert (Watcher importiert beim Start)"
else
    echo "   ⚠️  Keine verbrauchsdaten.csv in data/import/done/ gefunden!"
fi

# 4. Rebuild
echo ""
echo "4️⃣  Docker rebuild..."
docker compose build --no-cache
docker compose up -d --force-recreate

# 5. Warten auf Start + CSV-Import
echo ""
echo "5️⃣  Warte auf App-Start und CSV-Import..."
sleep 20

# Prüfen ob verbrauch wiederhergestellt wurde
RESULT=$(sqlite3 data/database.db "SELECT Tagstrom FROM verbrauch WHERE jahr=2026 AND monat=6" 2>/dev/null)
if [ -z "$RESULT" ] || [ "$RESULT" = "0.0" ]; then
    echo "   ⚠️  verbrauch scheint nicht korrekt - bitte manuell prüfen!"
else
    echo "   ✅ verbrauch wiederhergestellt (Jun 2026 Tagstrom=$RESULT)"
fi

# 6. PV-Historie importieren
echo ""
echo "6️⃣  PV-Zählerstand-Historie importieren..."
cd ../hc_pico
docker compose stop 2>/dev/null || true
cd ../hc_vbda

if python3 scripts/import_pv_stands.py 2>/dev/null; then
    echo "   ✅ PV-Historie importiert"
else
    echo "   ⚠️  PV-Import fehlgeschlagen (DB locked?) - ggf. manuell wiederholen"
fi

cd ../hc_pico
docker compose start 2>/dev/null || true
cd ../hc_vbda

# 7. Collect testen
echo ""
echo "7️⃣  Collector testen (Sensoren abfragen)..."
COLLECT=$(curl -sf -X POST "http://localhost:5050/api/collector/run" 2>/dev/null)
if echo "$COLLECT" | grep -q '"status": "ok"'; then
    echo "   ✅ Collect erfolgreich"
else
    echo "   ⚠️  Collect Ergebnis: $COLLECT"
fi

# 8. Ergebnis prüfen
echo ""
echo "8️⃣  Ergebnis prüfen..."
echo ""
echo "   meter_readings:"
sqlite3 data/database.db "SELECT date, ht_total, einsp_total, pv_total, gas_total, wasser_total FROM meter_readings ORDER BY date DESC LIMIT 3" 2>/dev/null
echo ""
echo "   verbrauch (2026):"
sqlite3 data/database.db "SELECT monat, Tagstrom, Photovoltaik, Einspeisung, Gas, Wasser FROM verbrauch WHERE jahr=2026 ORDER BY monat" 2>/dev/null

echo ""
echo "═══════════════════════════════════════════════════════"
echo "  ✅ Setup abgeschlossen!"
echo ""
echo "  Täglicher Collector läuft um 00:05 automatisch."
echo "  Manuell: make collect"
echo "  Backfill: make backfill-all"
echo "═══════════════════════════════════════════════════════"
