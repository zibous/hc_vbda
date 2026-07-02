# -*- coding: utf-8 -*-
"""
Daily Meter Reading Collector
==============================
Liest täglich Zählerstände (echte Displaywerte) direkt von Sensoren.
Historie aus verbrauch_displayvalues.csv.

Public API:
- start_collector()          – Startet Scheduler-Thread
- init_collector_db()        – DB-Tabelle anlegen
- collect_today()            – Sensoren lesen + vorläufiger Monatsabschluss
- collect_date(date)         – Backfill Tagesverbrauch für ein Datum
- backfill_range(from, to)   – Backfill für Zeitraum
- run_month_closing(y, m)    – Monatsabschluss manuell
- import_displayvalues_csv() – CSV-Import der historischen Zählerstände
"""

from app.services.collector.db import init_collector_db
from app.services.collector.csv_import import import_displayvalues_csv
from app.services.collector.month_closing import run_month_closing
from app.services.collector.core import collect_today, collect_date, backfill_range
from app.services.collector.scheduler import start_collector

__all__ = [
    "init_collector_db",
    "import_displayvalues_csv",
    "run_month_closing",
    "collect_today",
    "collect_date",
    "backfill_range",
    "start_collector",
]
