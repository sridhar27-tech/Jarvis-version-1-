import importlib.util
import pathlib
import unittest

_PATH = pathlib.Path(__file__).resolve().parents[1] / "core" / "metrics.py"
_SPEC = importlib.util.spec_from_file_location("jarvis_metrics", _PATH)
_MOD = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_MOD)
MetricsCollector = _MOD.MetricsCollector


class TestMetricsCollector(unittest.TestCase):
    def test_record_and_snapshot_and_reset(self):
        mc = MetricsCollector()
        mc.record_request("/chat", 10.0)
        mc.record_request("/chat", 30.0, is_error=True)

        snap = mc.snapshot()
        self.assertEqual(snap["total_requests"], 2)
        self.assertEqual(snap["total_errors"], 1)
        self.assertEqual(snap["endpoints"]["/chat"]["count"], 2)
        self.assertEqual(snap["endpoints"]["/chat"]["avg_latency_ms"], 20.0)

        mc.reset()
        self.assertEqual(mc.snapshot()["total_requests"], 0)


if __name__ == "__main__":
    unittest.main()
