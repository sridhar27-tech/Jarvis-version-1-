import importlib.util
import pathlib
import unittest

_PATH = pathlib.Path(__file__).resolve().parents[1] / "core" / "audit.py"
_SPEC = importlib.util.spec_from_file_location("jarvis_audit", _PATH)
_MOD = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_MOD)
AuditLogger = _MOD.AuditLogger


class TestAuditLogger(unittest.TestCase):
    def test_log_and_filter_and_retention(self):
        audit = AuditLogger(max_events=3)
        audit.log("login", actor="alice")
        audit.log("plugin_enable", actor="admin")
        audit.log("login", actor="bob")
        audit.log("logout", actor="alice")

        # Retention capped at 3
        self.assertEqual(len(audit.query(limit=10)), 3)
        self.assertEqual(len(audit.query(action="login")), 1)
        self.assertEqual(len(audit.query(actor="alice")), 1)
        audit.clear()
        self.assertEqual(len(audit.query()), 0)


if __name__ == "__main__":
    unittest.main()
