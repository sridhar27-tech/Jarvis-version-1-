import importlib.util
import pathlib
import unittest

_PATH = pathlib.Path(__file__).resolve().parents[1] / "core" / "feature_flags.py"
_SPEC = importlib.util.spec_from_file_location("jarvis_flags", _PATH)
_MOD = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_MOD)
FeatureFlagManager = _MOD.FeatureFlagManager


class TestFeatureFlagManager(unittest.TestCase):
    def test_flag_lifecycle(self):
        mgr = FeatureFlagManager()
        self.assertTrue(mgr.is_enabled("sse_streaming"))
        self.assertFalse(mgr.is_enabled("nonexistent"))
        mgr.set_flag("beta_ui", True, "Enable beta UI")
        self.assertTrue(mgr.is_enabled("beta_ui"))
        self.assertTrue(mgr.delete_flag("beta_ui"))
        self.assertFalse(mgr.delete_flag("beta_ui"))


if __name__ == "__main__":
    unittest.main()
