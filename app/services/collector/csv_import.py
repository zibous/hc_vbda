# -*- coding: utf-8 -*-
"""Einmaliger Import historischer Monats-Zählerstände aus CSV."""

import csv
import sqlite3
from datetime import date, timedelta
from pathlib import Path

from app.core.config import DB_PATH
from app.core.logging import setup_logger
from app.services.collector.config import DISPLAYVALUES_CSV
from app.services.collector.db import init_collector_db

log = setup_logger("collector.csv_import")


def _parse_de(val: str) -> float:
    """Parst deutsches Zahlenformat: 32.426,82 → 32426.82"""
    if not val or val.strip() == "":
        return 0.0
    val = val.strip().replace(".", "").replace(",", ".")
    try:
        return float(val)
    except ValueError:
        return 0.0


def import_displayvalues_csv(csv_path: str = None) -> dict:
    """Importiert verbrauch_displayvalues.csv in meter_readings.

    Jede Zeile wird als Monatsende-Zählerstand gespeichert.
    Format (Tab-separiert):
        Jahr  Monat  Datum  HT  NT  T1  T2  Gas  Wasser  Warmwasser

    HT/NT = Bezug-Zählerstände, T1/T2 = Einspeisung-Zählerstände.
    """
    path = Path(csv_path or DISPLAYVALUES_CSV)
    if not path.is_file():
        log.warning(f"Displayvalues CSV nicht gefunden: {path}")
        return {"status": "error", "message": f"Datei nicht gefunden: {path}"}

    init_collector_db()
    conn = sqlite3.connect(DB_PATH)
    imported = 0

    with open(path, "r", encoding="utf-8") as f:
        reader = csv.reader(f, delimiter="\t")

        for row in reader:
            if len(row) < 10:
                continue
            # Header überspringen
            if row[0].lower().startswith("jahr"):
                continue

            try:
                jahr = int(row[0])
                monat = int(row[1])
            except (ValueError, IndexError):
                continue

            ht = _parse_de(row[3])
            nt = _parse_de(row[4])
            t1 = _parse_de(row[5])
            t2 = _parse_de(row[6])
            gas = _parse_de(row[7])
            wasser = _parse_de(row[8])
            warmwasser = _parse_de(row[9])

            # Alles 0 → überspringen
            if ht == 0 and nt == 0 and gas == 0 and wasser == 0:
                continue

            # Datum = letzter Tag des Monats
            if monat == 12:
                last_day = f"{jahr:04d}-12-31"
            else:
                last_day = (date(jahr, monat + 1, 1) - timedelta(days=1)).strftime("%Y-%m-%d")

            einsp = t1 + t2

            conn.execute("""
                INSERT INTO meter_readings
                    (date, ht_total, nt_total, einsp_total, pv_total,
                     gas_total, wasser_total, warmwasser_total,
                     collected_at, source)
                VALUES (?, ?, ?, ?, NULL, ?, ?, ?, datetime('now'), 'csv')
                ON CONFLICT(date) DO UPDATE SET
                    ht_total = excluded.ht_total,
                    nt_total = excluded.nt_total,
                    einsp_total = excluded.einsp_total,
                    gas_total = excluded.gas_total,
                    wasser_total = excluded.wasser_total,
                    warmwasser_total = excluded.warmwasser_total,
                    source = 'csv'
            """, (last_day, ht, nt, einsp, gas, wasser, warmwasser))
            imported += 1

    conn.commit()
    conn.close()
    log.info(f"CSV importiert: {imported} Monats-Zählerstände")
    return {"status": "ok", "imported": imported}
