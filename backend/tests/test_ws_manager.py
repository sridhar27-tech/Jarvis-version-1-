import asyncio
import importlib.util
import pathlib
import unittest
from unittest.mock import AsyncMock

_WS_PATH = pathlib.Path(__file__).resolve().parents[1] / "api" / "ws_routes.py"
_SPEC = importlib.util.spec_from_file_location("jarvis_ws", _WS_PATH)
_MOD = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_MOD)
ConnectionManager = _MOD.ConnectionManager


class TestConnectionManager(unittest.TestCase):
    def test_connect_send_broadcast_disconnect(self):
        async def scenario():
            mgr = ConnectionManager()
            ws1 = AsyncMock()
            ws2 = AsyncMock()

            await mgr.connect("c1", ws1)
            await mgr.connect("c2", ws2)
            self.assertEqual(mgr.connection_count, 2)

            sent = await mgr.send_personal_message("c1", {"type": "ping"})
            self.assertTrue(sent)
            ws1.send_json.assert_awaited_once_with({"type": "ping"})

            missing = await mgr.send_personal_message("unknown", {"type": "ping"})
            self.assertFalse(missing)

            count = await mgr.broadcast({"type": "notice"})
            self.assertEqual(count, 2)

            mgr.disconnect("c1")
            self.assertEqual(mgr.connection_count, 1)

        asyncio.run(scenario())


if __name__ == "__main__":
    unittest.main()
