# -*- coding: utf-8 -*-
"""
home-verbrauchsdaten – FastAPI Application

Copyright © 2026 Peter. All rights reserved.

THIS SOFTWARE IS PROPRIETARY AND CONFIDENTIAL.
No part of this software may be reproduced, distributed, or transmitted
in any form or by any means without prior written permission.
"""

import logging
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from app.api.routes.appstatus import router as appstatus_router
from app.api.routes.data import router as data_router
from app.api.routes.health import router as health_router
from app.api.routes.kpi import router as kpi_router
from app.api.routes.collector import router as collector_router
from app.core.config import APP_NAME, APP_VERSION, HOST, PATHS, PORT, HA_DISCOVERY_ON
from app.core.logging import setup_logger
from app.core.webhook import notify_ha
from app.services.database import get_latest_month, import_csv
from app.services.ha_publisher import publish_discovery, publish_latest
from app.services.watcher import start_watcher
from app.services.collector import start_collector

log = setup_logger("main")

# --------------------------------------------------------------
# Uvicorn Access-Log: Health-Checks und Invalid-Requests filtern
# --------------------------------------------------------------
class _HealthFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        msg = record.getMessage()
        if "/api/health" in msg:
            return False
        if "Invalid HTTP request" in msg:
            return False
        return True


logging.getLogger("uvicorn.access").addFilter(_HealthFilter())
logging.getLogger("uvicorn.error").addFilter(_HealthFilter())


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup und Shutdown Events."""
    log.info("%s v%s starting on port %d", APP_NAME, APP_VERSION, PORT)

    # Datenbank initialisieren und CSV importieren
    import_csv()

    # File Watcher starten
    start_watcher()

    # Daily Collector starten (holt Tageswerte von hc_pico, hc_hwp1, hc_waga)
    start_collector()

    # MQTT Discovery und aktuelle Werte publizieren
    try:
        if HA_DISCOVERY_ON:
           publish_discovery()

        publish_latest(get_latest_month())

    except Exception as e:
        log.warning(f"MQTT nicht verfügbar, arbeite ohne MQTT weiter: {e}")
        notify_ha("error", message=f"MQTT nicht verfügbar: {e}", severity="warning")

    log.info("App initialisiert")
    yield
    log.info("%s shutting down", APP_NAME)


import os as _os

app = FastAPI(
    title=APP_NAME,
    version=APP_VERSION,
    root_path=_os.environ.get("ROOT_PATH", ""),
    lifespan=lifespan,
)

# --------------------------------------------------------------
# Templates (Frontend)
# --------------------------------------------------------------
templates = Jinja2Templates(directory=str(PATHS["templates"]))

# Zu dieser (falls dein static-Ordner in frontend/static liegt):
app.mount("/static", StaticFiles(directory="frontend/static"), name="static")

# --------------------------------------------------------------
# API Routes
# --------------------------------------------------------------
app.include_router(health_router, prefix="/api", tags=["health"])
app.include_router(appstatus_router, prefix="/api", tags=["status"])
app.include_router(data_router, prefix="/api", tags=["data"])
app.include_router(kpi_router, prefix="/api", tags=["kpi"])
app.include_router(collector_router, prefix="/api", tags=["collector"])

# --------------------------------------------------------------
# Middleware: iframe-freundliche Headers
# --------------------------------------------------------------
@app.middleware("http")
async def add_headers(request: Request, call_next):
    response = await call_next(request)
    if "X-Frame-Options" in response.headers:
        del response.headers["X-Frame-Options"]
    response.headers["Content-Security-Policy"] = "frame-ancestors *"
    if "text/html" in response.headers.get("content-type", ""):
        response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"
    return response

# --------------------------------------------------------------
# Dashboard HTML
# --------------------------------------------------------------
@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    import time

    base_url = str(request.scope.get("root_path", ""))
    return templates.TemplateResponse(
        "index.html",
        {"request": request, "base_url": base_url, "cache_ts": int(time.time())},
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host=HOST, port=PORT, reload=True)
