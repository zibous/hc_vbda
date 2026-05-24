# -*- coding: utf-8 -*-
"""
MQTT Client
============
Generischer MQTT Client mit graceful degradation.
Wenn Broker nicht erreichbar, wird ohne Fehler weitergearbeitet.
"""

import json
import socket

import paho.mqtt.client as mqtt

from app.core.config import MQTT_BROKER, MQTT_PASS, MQTT_PORT, MQTT_USER
from app.core.logging import setup_logger

log = setup_logger("mqtt")


def is_broker_reachable() -> bool:
    """Prüft ob MQTT Broker per TCP erreichbar ist (2s Timeout)."""
    try:
        with socket.create_connection((MQTT_BROKER, MQTT_PORT), timeout=2):
            return True
    except OSError:
        return False


def get_client(client_id: str = "") -> mqtt.Client:
    """Erstellt MQTT Client und verbindet. Wirft Exception wenn nicht erreichbar."""
    from app.core.config import APP_NAME

    cid = client_id or APP_NAME.replace("-", "_")
    c = mqtt.Client(client_id=cid)
    if MQTT_USER:
        c.username_pw_set(MQTT_USER, MQTT_PASS)
    c.connect(MQTT_BROKER, MQTT_PORT, 60)
    return c


def publish(topic: str, payload: dict | str, retain: bool = True) -> None:
    """Publiziert eine einzelne Nachricht."""
    c = get_client()
    msg = json.dumps(payload) if isinstance(payload, dict) else str(payload)
    c.publish(topic, msg, retain=retain)
    c.disconnect()
