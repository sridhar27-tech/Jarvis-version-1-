"""
Notification Hub for JARVIS v2.2
Centralized queue for system alerts, reminders, and integration notifications.
"""

from collections import deque
from datetime import datetime, timezone
import threading
from typing import Any, Deque, Dict, List
import uuid


class NotificationHub:
    """Thread-safe notification queue with read/unread tracking."""

    def __init__(self, max_items: int = 200):
        self._lock = threading.RLock()
        self._items: Deque[Dict[str, Any]] = deque(maxlen=max_items)

    def push(self, title: str, body: str, level: str = "info") -> Dict[str, Any]:
        item = {
            "id": str(uuid.uuid4())[:8],
            "title": title,
            "body": body,
            "level": level,
            "read": False,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        with self._lock:
            self._items.appendleft(item)
        return item

    def list_all(self, unread_only: bool = False) -> List[Dict[str, Any]]:
        with self._lock:
            items = list(self._items)
        return [i for i in items if not i["read"]] if unread_only else items

    def mark_read(self, notification_id: str) -> bool:
        with self._lock:
            for item in self._items:
                if item["id"] == notification_id:
                    item["read"] = True
                    return True
        return False

    def clear(self) -> None:
        with self._lock:
            self._items.clear()


notification_hub = NotificationHub()
