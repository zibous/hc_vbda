#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Einmaliges Script: PV-Zählerstand-Historie in meter_readings eintragen.

Berechnet den kumulierten PV-Gesamtertrag pro Monatsende rückwärts
aus den Tageserträgen in der hc_pico DB.

Nutzung:
    python3 scripts/import_pv_stands.py
"""

import sqlite3
from datetime import date, timedelta
from pathlib import Path

# Pfade anpassen falls nötig
PICO_DB = Path("/dockerapps/apps_v2/hc_pico/data/pv_data.db")
VBDA_DB = Path("/dockerapps/apps_v2/hc_vbda/data/database.db")

# Aktueller PV-Gesamtzählerstand (vom Kostal Piko Display)
PV_CURRENT_TOTAL = 51647.0


def main():
    # 1. Tageserträge aus hc_pico DB laden
    pico_conn = sqlite3.connect(f"file:{PICO_DB}?mode=ro", uri=True)
    rows = pico_conn.execute("""
        SELECT substr(period_key, 1, 7) as monat, SUM(energy_kwh) as kwh
        FROM pv_history WHERE period_type = 'day'
        GROUP BY monat
        ORDER BY monat
    """).fetchall()
    pico_conn.close()

    if not rows:
        print("Keine PV-Daten gefunden!")
        return

    # 2. Kumulierten Stand pro Monatsende berechnen (rückwärts vom aktuellen Stand)
    monthly = [(r[0], r[1]) for r in rows]
    total_kwh = sum(kwh for _, kwh in monthly)

    # Stand am Ende jedes Monats = aktueller Stand − alles was DANACH kam
    kwh_after = 0.0
    pv_stands = []
    for monat, kwh in reversed(monthly):
        stand = round(PV_CURRENT_TOTAL - kwh_after, 0)
        pv_stands.append((monat, stand))
        kwh_after += kwh

    pv_stands.reverse()

    # 3. In meter_readings eintragen
    vbda_conn = sqlite3.connect(str(VBDA_DB))

    # Sicherstellen dass Tabelle existiert
    vbda_conn.execute("""
        CREATE TABLE IF NOT EXISTS meter_readings (
            date TEXT PRIMARY KEY,
            ht_total REAL, nt_total REAL, einsp_total REAL,
            bezug_day REAL DEFAULT 0, einsp_day REAL DEFAULT 0,
            pv_total REAL,
            gas_total REAL, wasser_total REAL, warmwasser_total REAL,
            collected_at TEXT, source TEXT DEFAULT 'sensor'
        )
    """)

    updated = 0
    for monat, stand in pv_stands:
        # Datum = letzter Tag des Monats
        y, m = int(monat[:4]), int(monat[5:7])
        if m == 12:
            last_day = f"{y}-12-31"
        else:
            last_day = (date(y, m + 1, 1) - timedelta(days=1)).strftime("%Y-%m-%d")

        vbda_conn.execute("""
            INSERT INTO meter_readings (date, pv_total, collected_at, source)
            VALUES (?, ?, datetime('now'), 'pv_calc')
            ON CONFLICT(date) DO UPDATE SET
                pv_total = excluded.pv_total
        """, (last_day, stand))
        updated += 1

    vbda_conn.commit()
    vbda_conn.close()

    print(f"✅ {updated} PV-Monats-Zählerstände importiert")
    print(f"   Zeitraum: {pv_stands[0][0]} bis {pv_stands[-1][0]}")
    print(f"   Erster Stand: {pv_stands[0][1]:.0f} kWh")
    print(f"   Letzter Stand: {pv_stands[-1][1]:.0f} kWh")


if __name__ == "__main__":
    main()
