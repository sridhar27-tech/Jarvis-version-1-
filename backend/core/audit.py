"""
Structured Security Audit Logger for JARVIS v2.1
Records auth, configuration, plugin, and admin events with bounded retention.
"""

from collections import deque
from datetime import datetime
import threading
from typing import Any, Deque, Dict, List, Optional


class AuditLogger:
    """Thread-safe ring-buffer audit event logger."""

    def __init__(self, max_events: int = 1000):
        self._lock = threading.RLock()
        self._events: Deque[Dict[str, Any]] = deque(maxlen=max_events)

    def log(
        self,
        action: str,
        actor: str = "system",
        status: str = "success",
        details: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        event = {
            "timestamp": datetime.utcnow().isoformat(),
            "action": action,
            "actor": actor,
            "status": status,
            "details": details or {},
        }
        with self._lock:
            self._events.appendleft(event)
        return event

    def query(
        self,
        action: Optional[str] = None,
        actor: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> List[Dict[str, Any]]:
        with self._lock:
            items = list(self._events)
        if action:
            items = [e for e in items if e["action"] == action]
        if actor:
            items = [e for e in items if e["actor"] == actor]
        return items[offset : offset + limit]

    def clear(self) -> None:
        with self._lock:
            self._events.clear()


audit_logger = AuditLogger()
