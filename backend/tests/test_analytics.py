import importlib.util
import pathlib
import unittest

_PATH = pathlib.Path(__file__).resolve().parents[1] / "core" / "analytics.py"
_SPEC = importlib.util.spec_from_file_location("jarvis_analytics", _PATH)
_MOD = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_MOD)
UsageAnalytics = _MOD.UsageAnalytics


class TestUsageAnalytics(unittest.TestCase):
    def test_track_summary_reset(self):
        ua = UsageAnalytics()
        ua.track_skill("calculator")
        ua.track_skill("calculator")
        ua.track_model("llama3")
        ua.track_feature("sse")

        snap = ua.summary()
        self.assertEqual(snap["skills"]["calculator"], 2)
        self.assertEqual(snap["models"]["llama3"], 1)
        self.assertEqual(snap["total_events"], 4)
        ua.reset()
        self.assertEqual(ua.summary()["total_events"], 0)


if __name__ == "__main__":
    unittest.main()
