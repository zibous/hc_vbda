# -*- coding: utf-8 -*-
"""Scheduler: startet den Collector täglich zur konfigurierten Zeit."""

import time
from datetime import datetime, timedelta
from pathlib import Path
from threading import Thread

from app.core.logging import setup_logger
from app.services.collector.config import COLLECTOR_ENABLED, COLLECTOR_TIME, DISPLAYVALUES_CSV
from app.services.collector.db import init_collector_db
from app.services.collector.csv_import import import_displayvalues_csv
from app.services.collector.core import collect_today

log = setup_logger("collector.scheduler")


def _scheduler_loop():
    """Wartet bis zur konfigurierten Uhrzeit und führt collect_today aus."""
    log.info(f"Scheduler gestartet (täglich um {COLLECTOR_TIME})")

    while True:
        now = datetime.now()
        target_h, target_m = map(int, COLLECTOR_TIME.split(":"))
        target = now.replace(hour=target_h, minute=target_m, second=0, microsecond=0)
        if target <= now:
            target += timedelta(days=1)

        wait_sec = (target - now).total_seconds()
        log.debug(f"Nächste Ausführung in {wait_sec:.0f}s ({target.strftime('%H:%M')})")
        time.sleep(wait_sec)

        try:
            collect_today()
        except Exception as e:
            log.error(f"Collector-Fehler: {e}", exc_info=True)


def start_collector():
    """Startet den Collector (DB init + CSV-Import + Scheduler-Thread)."""
    if not COLLECTOR_ENABLED:
        log.info("Collector deaktiviert (COLLECTOR_ENABLED=false)")
        return

    # DB-Tabelle anlegen
    init_collector_db()

    # Einmaliger CSV-Import nur wenn meter_readings leer ist
    import sqlite3
    from app.core.config import DB_PATH
    conn = sqlite3.connect(DB_PATH)
    count = conn.execute("SELECT COUNT(*) FROM meter_readings").fetchone()[0]
    conn.close()

    if count == 0:
        csv_path = Path(DISPLAYVALUES_CSV)
        if csv_path.is_file():
            import_displayvalues_csv(str(csv_path))
            log.info("CSV-Import durchgeführt (meter_readings war leer)")
    else:
        log.debug(f"meter_readings hat {count} Einträge, CSV-Import übersprungen")

    # Scheduler-Thread starten
    t = Thread(target=_scheduler_loop, daemon=True, name="collector")
    t.start()
