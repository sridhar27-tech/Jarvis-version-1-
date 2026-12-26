"""
Token Bucket Rate Limiter for JARVIS v2.2
Provides burst-friendly per-client request throttling.
"""

import threading
import time
from typing import Dict, Tuple


class TokenBucketRateLimiter:
    """In-memory per-key token bucket rate limiter."""

    def __init__(self, capacity: int = 60, refill_rate_per_second: float = 1.0):
        self.capacity = float(capacity)
        self.refill_rate = float(refill_rate_per_second)
        self._lock = threading.RLock()
        self._buckets: Dict[str, Tuple[float, float]] = {}

    def allow(self, key: str, tokens: float = 1.0) -> bool:
        now = time.monotonic()
        with self._lock:
            current_tokens, last_refill = self._buckets.get(key, (self.capacity, now))
            elapsed = max(0.0, now - last_refill)
            current_tokens = min(self.capacity, current_tokens + elapsed * self.refill_rate)
            if current_tokens >= tokens:
                self._buckets[key] = (current_tokens - tokens, now)
                return True
            self._buckets[key] = (current_tokens, now)
            return False

    def remaining(self, key: str) -> float:
        now = time.monotonic()
        with self._lock:
            current_tokens, last_refill = self._buckets.get(key, (self.capacity, now))
            elapsed = max(0.0, now - last_refill)
            return round(min(self.capacity, current_tokens + elapsed * self.refill_rate), 2)

    def reset(self, key: str) -> None:
        with self._lock:
            self._buckets.pop(key, None)


token_rate_limiter = TokenBucketRateLimiter()
