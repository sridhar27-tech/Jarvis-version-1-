"""
Feature Flag Manager for JARVIS v2.2
Enables safe runtime toggling of experimental features.
"""

import threading
from typing import Dict, List


class FeatureFlagManager:
    """Thread-safe in-memory feature flag registry."""

    def __init__(self):
        self._lock = threading.RLock()
        self._flags: Dict[str, Dict[str, object]] = {
            "sse_streaming": {"enabled": True, "description": "Enable /chat/stream SSE responses"},
            "rag_auto_inject": {"enabled": False, "description": "Automatically inject RAG context on /chat"},
            "plugin_hot_reload": {"enabled": True, "description": "Allow runtime plugin reloading"},
            "voice_wake_word": {"enabled": True, "description": "Enable wake word listener"},
        }

    def is_enabled(self, name: str, default: bool = False) -> bool:
        with self._lock:
            flag = self._flags.get(name)
            return bool(flag["enabled"]) if flag is not None else default

    def set_flag(self, name: str, enabled: bool, description: str = "") -> Dict[str, object]:
        with self._lock:
            existing = self._flags.get(name, {})
            entry = {
                "enabled": bool(enabled),
                "description": description or existing.get("description", ""),
            }
            self._flags[name] = entry
            return {"name": name, **entry}

    def list_flags(self) -> List[Dict[str, object]]:
        with self._lock:
            return [{"name": k, **v} for k, v in sorted(self._flags.items())]

    def delete_flag(self, name: str) -> bool:
        with self._lock:
            return self._flags.pop(name, None) is not None


feature_flags = FeatureFlagManager()
