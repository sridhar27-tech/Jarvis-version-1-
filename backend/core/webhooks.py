"""
Webhook Dispatcher for JARVIS v2.2
Supports registering webhook endpoints and signing payloads with HMAC-SHA256.
"""

from dataclasses import dataclass, field
import hashlib
import hmac
import json
from typing import Any, Dict, List, Optional
import uuid


@dataclass
class WebhookSubscription:
    webhook_id: str
    url: str
    events: List[str]
    secret: str = ""
    active: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "webhook_id": self.webhook_id,
            "url": self.url,
            "events": self.events,
            "active": self.active,
        }


class WebhookDispatcher:
    """Manages webhook subscriptions and payload signing."""

    def __init__(self):
        self._subscriptions: Dict[str, WebhookSubscription] = {}

    @staticmethod
    def sign_payload(payload: Dict[str, Any], secret: str) -> str:
        body = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
        return hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()

    def register(self, url: str, events: List[str], secret: str = "") -> WebhookSubscription:
        wid = str(uuid.uuid4())[:8]
        sub = WebhookSubscription(webhook_id=wid, url=url, events=events, secret=secret)
        self._subscriptions[wid] = sub
        return sub

    def list_subscriptions(self) -> List[Dict[str, Any]]:
        return [s.to_dict() for s in self._subscriptions.values()]

    def remove(self, webhook_id: str) -> bool:
        return self._subscriptions.pop(webhook_id, None) is not None

    def matching(self, event_name: str) -> List[WebhookSubscription]:
        return [
            s for s in self._subscriptions.values()
            if s.active and (event_name in s.events or "*" in s.events)
        ]

    def build_delivery(self, sub: WebhookSubscription, event_name: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        envelope = {"event": event_name, "data": payload}
        headers = {"Content-Type": "application/json", "X-Jarvis-Event": event_name}
        if sub.secret:
            headers["X-Jarvis-Signature"] = self.sign_payload(envelope, sub.secret)
        return {"url": sub.url, "headers": headers, "body": envelope}


webhook_dispatcher = WebhookDispatcher()
