import requests
import json
import time
from datetime import datetime
from pydantic import BaseModel
from threading import Lock
from aegis_core.config.logging_config import logger
from aegis_core.security.vault_client import secrets

class AlertPayload(BaseModel):
    severity: str
    component: str
    message: str
    timestamp: str
    details: dict

class AlertManager:
    def __init__(self, cooldown_seconds=300):
        self.webhook_url = secrets.get_secret("observability", "slack_webhook_url")
        self.cooldown_seconds = cooldown_seconds
        self._history = {} # Key: Timestamp
        self._lock = Lock()

    def send_alert(self, severity: str, message: str, details: dict = {}):
        """
        Smart Alerting with De-duplication.
        """
        alert_key = f"{severity}:{message}"
        
        with self._lock:
            last_sent = self._history.get(alert_key, 0)
            now = time.time()
            
            # OPTIMIZATION: Silence noise if sent recently
            if now - last_sent < self.cooldown_seconds:
                # Log to console only, skip webhook
                logger.warning(f"🔇 [Suppressed] {message} (Cooldown active)")
                return

            # Update history
            self._history[alert_key] = now

        # Create Payload
        payload = AlertPayload(
            severity=severity,
            component="Aegis-MLOps",
            message=message,
            timestamp=datetime.utcnow().isoformat(),
            details=details
        )

        # 1. Always Log (for Splunk/ELK)
        log_method = logger.error if severity == "CRITICAL" else logger.warning
        log_method(f"🚨 [ALERT] {message}", extra={"payload": payload.dict()})

        # 2. Webhook (Slack/PagerDuty) - Only passes if cooldown check passed
        if self.webhook_url and "http" in self.webhook_url:
            self._dispatch_webhook(payload)

    def _dispatch_webhook(self, payload: AlertPayload):
        try:
            slack_msg = {
                "text": f"*{payload.severity}*: {payload.message}\n`{payload.timestamp}`"
            }
            # Fire and forget (timeout short)
            requests.post(self.webhook_url, json=slack_msg, timeout=1.0)
        except Exception:
            pass # Never crash app due to logging failure

alerter = AlertManager(cooldown_seconds=60) # 1 minute cooldown for demo