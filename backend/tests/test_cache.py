import importlib.util
import pathlib
import time
import unittest

_CACHE_PATH = pathlib.Path(__file__).resolve().parents[1] / "core" / "cache.py"
_SPEC = importlib.util.spec_from_file_location("jarvis_cache", _CACHE_PATH)
_MOD = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_MOD)
CacheManager = _MOD.CacheManager


class TestCacheManager(unittest.TestCase):
    def setUp(self):
        self.cache = CacheManager(redis_url=None, default_ttl=10)

    def test_set_and_get(self):
        self.assertTrue(self.cache.set("greeting", {"msg": "hello"}))
        self.assertEqual(self.cache.get("greeting"), {"msg": "hello"})

    def test_ttl_expiration(self):
        self.cache.set("short", "value", ttl=1)
        self.assertEqual(self.cache.get("short"), "value")
        time.sleep(1.05)
        self.assertIsNone(self.cache.get("short"))

    def test_delete_and_clear(self):
        self.cache.set("a", 1)
        self.cache.set("b", 2)
        self.assertTrue(self.cache.delete("a"))
        self.assertFalse(self.cache.delete("a"))
        self.assertEqual(self.cache.clear(), 1)
        self.assertIsNone(self.cache.get("b"))

    def test_stats_tracking(self):
        self.cache.set("k", "v")
        self.cache.get("k")
        self.cache.get("missing")
        stats = self.cache.stats()
        self.assertEqual(stats["backend"], "memory")
        self.assertEqual(stats["hits"], 1)
        self.assertEqual(stats["misses"], 1)
        self.assertEqual(stats["hit_rate_percent"], 50.0)


if __name__ == "__main__":
    unittest.main()
