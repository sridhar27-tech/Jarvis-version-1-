import importlib.util
import pathlib
import unittest

_PATH = pathlib.Path(__file__).resolve().parents[1] / "core" / "notifications.py"
_SPEC = importlib.util.spec_from_file_location("jarvis_notifications", _PATH)
_MOD = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_MOD)
NotificationHub = _MOD.NotificationHub


class TestNotificationHub(unittest.TestCase):
    def test_push_read_clear(self):
        hub = NotificationHub()
        item = hub.push("Alert", "Disk space low", level="warning")
        self.assertEqual(len(hub.list_all(unread_only=True)), 1)
        self.assertTrue(hub.mark_read(item["id"]))
        self.assertEqual(len(hub.list_all(unread_only=True)), 0)
        hub.clear()
        self.assertEqual(len(hub.list_all()), 0)


if __name__ == "__main__":
    unittest.main()
