"""
Usage Analytics Tracker for JARVIS v2.2
Tracks feature usage, skill invocations, and model selection counts.
"""

from collections import Counter
import threading
from typing import Any, Dict


class UsageAnalytics:
    """Thread-safe usage analytics aggregator."""

    def __init__(self):
        self._lock = threading.RLock()
        self._skills = Counter()
        self._models = Counter()
        self._features = Counter()

    def track_skill(self, skill_name: str) -> None:
        with self._lock:
            self._skills[skill_name] += 1

    def track_model(self, model_name: str) -> None:
        with self._lock:
            self._models[model_name] += 1

    def track_feature(self, feature_name: str) -> None:
        with self._lock:
            self._features[feature_name] += 1

    def summary(self) -> Dict[str, Any]:
        with self._lock:
            return {
                "skills": dict(self._skills.most_common()),
                "models": dict(self._models.most_common()),
                "features": dict(self._features.most_common()),
                "total_events": sum(self._skills.values()) + sum(self._models.values()) + sum(self._features.values()),
            }

    def reset(self) -> None:
        with self._lock:
            self._skills.clear()
            self._models.clear()
            self._features.clear()


usage_analytics = UsageAnalytics()
