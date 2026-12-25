"""
In-Memory Observability Metrics Collector for JARVIS v2.1
Tracks request counts, error counts, and latency statistics per endpoint.
"""

from collections import defaultdict
import threading
import time
from typing import Any, Dict


class MetricsCollector:
    """Thread-safe request and latency metrics tracker."""

    def __init__(self):
        self._lock = threading.RLock()
        self._started_at = time.time()
        self._total_requests = 0
        self._total_errors = 0
        self._endpoint_counts: Dict[str, int] = defaultdict(int)
        self._endpoint_latency_ms: Dict[str, float] = defaultdict(float)

    def record_request(self, endpoint: str, duration_ms: float, is_error: bool = False) -> None:
        with self._lock:
            self._total_requests += 1
            if is_error:
                self._total_errors += 1
            self._endpoint_counts[endpoint] += 1
            self._endpoint_latency_ms[endpoint] += max(0.0, duration_ms)

    def snapshot(self) -> Dict[str, Any]:
        with self._lock:
            endpoints = {}
            for ep, count in self._endpoint_counts.items():
                avg_ms = round(self._endpoint_latency_ms[ep] / count, 2) if count > 0 else 0.0
                endpoints[ep] = {"count": count, "avg_latency_ms": avg_ms}
            return {
                "uptime_seconds": round(time.time() - self._started_at, 2),
                "total_requests": self._total_requests,
                "total_errors": self._total_errors,
                "endpoints": endpoints,
            }

    def reset(self) -> None:
        with self._lock:
            self._total_requests = 0
            self._total_errors = 0
            self._endpoint_counts.clear()
            self._endpoint_latency_ms.clear()


metrics_collector = MetricsCollector()
