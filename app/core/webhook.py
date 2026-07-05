# -*- coding: utf-8 -*-
"""
Webhook-Modul für Home Assistant Benachrichtigungen
"""

from typing import Any, Dict, Optional

import requests

from app.core.config import HA_WEBHOOK_ID, HA_WEBHOOK_URL
from app.core.logging import setup_logger

log = setup_logger("webhooks")


class Webhook:
    def __init__(self, base_url: str, webhook_id: str, timeout: int = 5, log_file: str = None):
        self.base_url = base_url.rstrip("/")
        self.webhook_id = webhook_id
        self.timeout = timeout
        self.log_file = log_file

    @property
    def url(self) -> str:
        return f"{self.base_url}/api/webhook/{self.webhook_id}"

    def send(self, data: Optional[Dict[str, Any]] = None) -> bool:
        try:
            response = requests.post(self.url, json=data or {}, timeout=self.timeout)
            response.raise_for_status()
            # self._log_payload(data, ok=True)
            return True
        except requests.RequestException as e:
            log.debug(f"Webhook send failed: {e}")
            self._log_payload(data, ok=False, error=str(e))
            return False

    def _log_payload(self, data: Optional[Dict[str, Any]], ok: bool, error: str = None):
        """Schreibt jeden Webhook-Payload in eine JSONL-Datei."""
        if not self.log_file:
            return
        try:
            import json, os
            from datetime import datetime
            os.makedirs(os.path.dirname(self.log_file), exist_ok=True)
            entry = {
                "ts": datetime.now().isoformat(timespec="seconds"),
                "webhook_id": self.webhook_id,
                "ok": ok,
            }
            if data:
                entry.update(data)
            if error:
                entry["error"] = error
            with open(self.log_file, "a", encoding="utf-8") as f:
                f.write(json.dumps(entry, ensure_ascii=False) + "\n")
        except Exception:
            pass


_webhook: Optional[Webhook] = None


def _get_webhook() -> Optional[Webhook]:
    global _webhook
    if _webhook is not None:
        return _webhook
    if HA_WEBHOOK_URL and HA_WEBHOOK_ID:
        _webhook = Webhook(HA_WEBHOOK_URL, HA_WEBHOOK_ID, log_file="logs/webhooks.json")
        return _webhook
    return None


def notify_ha(event: str, **kwargs) -> bool:
    """Send a webhook event to Home Assistant (if configured)."""
    wh = _get_webhook()
    if not wh:
        return False
    try:
        from datetime import datetime

        from app.core.config import APP_NAME

        payload: Dict[str, Any] = {
            "event": event,
            "device": APP_NAME,
            "timestamp": datetime.now().isoformat(),
        }
        payload.update(kwargs)
        ok = wh.send(payload)
        if ok:
            log.debug(f"Webhook sent: {event}")
        return ok
    except Exception as e:
        log.debug(f"Webhook error: {e}")
        return False
