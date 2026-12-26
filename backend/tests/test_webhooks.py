import importlib.util
import pathlib
import unittest

_PATH = pathlib.Path(__file__).resolve().parents[1] / "core" / "webhooks.py"
_SPEC = importlib.util.spec_from_file_location("jarvis_webhooks", _PATH)
_MOD = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_MOD)
WebhookDispatcher = _MOD.WebhookDispatcher


class TestWebhookDispatcher(unittest.TestCase):
    def test_register_match_sign_remove(self):
        disp = WebhookDispatcher()
        sub = disp.register("https://example.com/hook", ["chat.created"], secret="topsecret")
        self.assertEqual(len(disp.matching("chat.created")), 1)
        self.assertEqual(len(disp.matching("other.event")), 0)

        delivery = disp.build_delivery(sub, "chat.created", {"msg": "hi"})
        self.assertIn("X-Jarvis-Signature", delivery["headers"])
        self.assertTrue(disp.remove(sub.webhook_id))


if __name__ == "__main__":
    unittest.main()
