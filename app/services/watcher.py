# -*- coding: utf-8 -*-
"""
CSV Import Watcher
===================
Überwacht ein Verzeichnis auf neue CSV-Dateien und importiert sie.
"""

import os
import shutil
import time
from threading import Thread

from app.core.config import IMPORT_DIR, IMPORT_DONE_DIR, IMPORT_POLL_SEC
from app.core.logging import setup_logger
from app.core.webhook import notify_ha
from app.core.cache_registry import dashboard_cache

from app.services.database import import_csv_file


log = setup_logger("watcher")


def _process(path: str):
    try:
        result = import_csv_file(path)

        log.info(
            f"Importiert: {result['file']} — "
            f"{result['inserted']} neu, {result['updated']} aktualisiert"
        )

        # ✅ HIER: Cache invalidieren (SOFORT nach DB-Update)
        dashboard_cache.invalidate()

        os.makedirs(IMPORT_DONE_DIR, exist_ok=True)
        shutil.move(path, os.path.join(IMPORT_DONE_DIR, os.path.basename(path)))

    except Exception as e:
        log.error(f"Fehler beim Import von {path}: {e}")
        notify_ha(
            "error",
            message=f"CSV Import fehlgeschlagen: {path}: {e}",
            severity="warning",
        )


def _watch():
    os.makedirs(IMPORT_DIR, exist_ok=True)
    log.info(f"Watcher gestartet — überwache: {IMPORT_DIR}")
    while True:
        for fname in sorted(os.listdir(IMPORT_DIR)):
            if fname.lower().endswith(".csv"):
                _process(os.path.join(IMPORT_DIR, fname))
        time.sleep(IMPORT_POLL_SEC)


def start_watcher():
    t = Thread(target=_watch, daemon=True)
    t.start()
