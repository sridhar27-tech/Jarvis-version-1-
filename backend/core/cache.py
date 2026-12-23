"""
Caching Layer for JARVIS v2.0
Supports Redis when configured and available, with an automatic thread-safe
in-memory TTL fallback so caching works seamlessly in local/dev environments.
"""

import json
import logging
import os
import threading
import time
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)

try:
    import redis
    REDIS_AVAILABLE = True
except ImportError:
    REDIS_AVAILABLE = False


class CacheManager:
    """Unified cache manager with Redis primary and in-memory TTL fallback."""

    def __init__(self, redis_url: Optional[str] = None, default_ttl: int = 300):
        self.default_ttl = default_ttl
        self._lock = threading.RLock()
        self._memory_store: Dict[str, tuple[Any, float]] = {}
        self._hits = 0
        self._misses = 0
        self._redis_client = None

        url = redis_url or os.getenv("REDIS_URL")
        if url and REDIS_AVAILABLE:
            try:
                client = redis.from_url(url, decode_responses=True)
                client.ping()
                self._redis_client = client
                logger.info("Connected to Redis cache backend")
            except Exception as exc:
                logger.warning(f"Redis unavailable ({exc}); using in-memory TTL cache")

    @property
    def backend_name(self) -> str:
        return "redis" if self._redis_client is not None else "memory"

    def get(self, key: str) -> Optional[Any]:
        """Retrieve a cached value by key, returning None if missing or expired."""
        if self._redis_client is not None:
            try:
                raw = self._redis_client.get(key)
                if raw is not None:
                    self._hits += 1
                    return json.loads(raw)
                self._misses += 1
                return None
            except Exception as exc:
                logger.warning(f"Redis get error for {key}: {exc}")

        with self._lock:
            entry = self._memory_store.get(key)
            if entry is None:
                self._misses += 1
                return None
            value, expires_at = entry
            if expires_at is not None and time.monotonic() > expires_at:
                del self._memory_store[key]
                self._misses += 1
                return None
            self._hits += 1
            return value

    def set(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        """Store a value in the cache with an optional TTL in seconds."""
        effective_ttl = self.default_ttl if ttl is None else ttl
        if self._redis_client is not None:
            try:
                payload = json.dumps(value)
                if effective_ttl > 0:
                    self._redis_client.setex(key, effective_ttl, payload)
                else:
                    self._redis_client.set(key, payload)
                return True
            except Exception as exc:
                logger.warning(f"Redis set error for {key}: {exc}")

        expires_at = (time.monotonic() + effective_ttl) if effective_ttl > 0 else None
        with self._lock:
            self._memory_store[key] = (value, expires_at)
        return True

    def delete(self, key: str) -> bool:
        """Delete a single key from the cache."""
        if self._redis_client is not None:
            try:
                return bool(self._redis_client.delete(key))
            except Exception as exc:
                logger.warning(f"Redis delete error for {key}: {exc}")

        with self._lock:
            return self._memory_store.pop(key, None) is not None

    def clear(self) -> int:
        """Clear all cached entries and return the number of cleared keys."""
        if self._redis_client is not None:
            try:
                count = int(self._redis_client.dbsize())
                self._redis_client.flushdb()
                return count
            except Exception as exc:
                logger.warning(f"Redis clear error: {exc}")

        with self._lock:
            count = len(self._memory_store)
            self._memory_store.clear()
            return count

    def stats(self) -> Dict[str, Any]:
        """Return cache backend, key count, and hit/miss metrics."""
        with self._lock:
            now = time.monotonic()
            expired = [k for k, (_, exp) in self._memory_store.items() if exp is not None and now > exp]
            for k in expired:
                del self._memory_store[k]
            mem_keys = len(self._memory_store)

        keys = mem_keys
        if self._redis_client is not None:
            try:
                keys = int(self._redis_client.dbsize())
            except Exception:
                pass

        total = self._hits + self._misses
        hit_rate = round((self._hits / total) * 100, 2) if total > 0 else 0.0
        return {
            "backend": self.backend_name,
            "keys": keys,
            "hits": self._hits,
            "misses": self._misses,
            "hit_rate_percent": hit_rate,
            "default_ttl_seconds": self.default_ttl,
        }


cache_manager = CacheManager()
