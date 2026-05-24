# -*- coding: utf-8 -*-
"""
App Status Route für das Übersichtsdashboard.
Liefert kompakte Statusinformationen der Anwendung.
"""

from fastapi import APIRouter

from app.core.config import APP_NAME, APP_VERSION, MQTT_BROKER, MQTT_PORT, PORT
from app.core.mqtt import is_broker_reachable
from app.services.database import get_all_years, get_latest_month

router = APIRouter()


@router.get("/appstatus")
async def appstatus():
    """Status-Endpoint für das zentrale Dashboard."""
    mqtt_ok = is_broker_reachable()
    latest = get_latest_month()
    years = get_all_years()

    return {
        "app": APP_NAME,
        "version": APP_VERSION,
        "status": "ok",
        "port": PORT,
        "mqtt": {
            "broker": MQTT_BROKER,
            "port": MQTT_PORT,
            "connected": mqtt_ok,
        },
        "data": {
            "years": len(years),
            "year_range": f"{years[0]}–{years[-1]}" if years else "",
            "latest_month": f"{latest.get('jahr', '')}-{latest.get('monat', ''):02d}" if latest else "",
        },
    }
