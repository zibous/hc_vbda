# -*- coding: utf-8 -*-
"""
Home Assistant MQTT Publisher
==============================
Publiziert Discovery Messages und aktuelle Werte an Home Assistant.
Sensor-Definitionen kommen aus config/sensors.yaml.
"""

import json
import time

import yaml

from app.core.config import HA_BASETOPIC, HA_DISCOVERY, PATHS
from app.core.logging import setup_logger
from app.core.mqtt import get_client

log = setup_logger("ha_publisher")

# Sensor-Konfiguration aus YAML laden
_SENSORS_FILE = PATHS["config"] / "sensors.yaml"
_config: dict = {}


def _load_config() -> dict:
    global _config
    if _config:
        return _config
    if _SENSORS_FILE.exists():
        with open(_SENSORS_FILE, "r", encoding="utf-8") as f:
            _config = yaml.safe_load(f) or {}
    else:
        log.warning("sensors.yaml nicht gefunden: %s", _SENSORS_FILE)
    return _config


def get_sensors() -> dict:
    """Gibt Sensor-Definitionen zurück."""
    return _load_config().get("sensors", {})


def get_device_info() -> dict:
    """Gibt Device-Info für HA Discovery zurück."""
    return _load_config().get("device", {})


def publish_discovery() -> None:
    """Publiziert HA MQTT Discovery Messages."""
    sensors = get_sensors()
    device_info = get_device_info()
    c = get_client()

    for key, sensor in sensors.items():
        topic = f"{HA_DISCOVERY}/sensor/{HA_BASETOPIC}_{key}/config"
        payload = {
            "name": f"Verbrauch {sensor['name']}",
            "unique_id": f"{HA_BASETOPIC}_{key}",
            "state_topic": f"{HA_BASETOPIC}/{key}",
            "unit_of_measurement": sensor["unit"],
            "icon": sensor["icon"],
            "device": device_info,
        }
        c.publish(topic, json.dumps(payload), retain=True)

    c.disconnect()
    log.info("Discovery publiziert (%d Sensoren)", len(sensors))


def publish_latest(data: dict) -> None:
    """Publiziert aktuelle Werte."""
    sensors = get_sensors()
    c = get_client()
    c.loop_start()

    for key, sensor in sensors.items():
        val = data.get(sensor["name"], 0.0)
        c.publish(f"{HA_BASETOPIC}/{key}", round(val, 2), retain=True)

    time.sleep(0.5)
    c.loop_stop()
    c.disconnect()
    log.debug("Latest Werte publiziert")
