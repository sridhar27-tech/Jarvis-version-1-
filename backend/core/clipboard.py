"""
Clipboard History Manager for JARVIS v2.2
Stores recent snippets with bounded retention for quick recall.
"""

from collections import deque
from datetime import datetime, timezone
import threading
from typing import Any, Deque, Dict, List


class ClipboardHistory:
    """Thread-safe bounded clipboard history store."""

    def __init__(self, max_entries: int = 100):
        self._lock = threading.RLock()
        self._entries: Deque[Dict[str, Any]] = deque(maxlen=max_entries)

    def add(self, text: str, source: str = "desktop") -> Dict[str, Any]:
        entry = {
            "text": text,
            "source": source,
            "saved_at": datetime.now(timezone.utc).isoformat(),
        }
        with self._lock:
            self._entries.appendleft(entry)
        return entry

    def list_entries(self, limit: int = 25) -> List[Dict[str, Any]]:
        with self._lock:
            return list(self._entries)[: max(1, limit)]

    def clear(self) -> None:
        with self._lock:
            self._entries.clear()


clipboard_history = ClipboardHistory()
