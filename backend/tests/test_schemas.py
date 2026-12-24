import importlib.util
import pathlib
import unittest
from pydantic import ValidationError

_SCHEMAS_PATH = pathlib.Path(__file__).resolve().parents[1] / "api" / "schemas.py"
_SPEC = importlib.util.spec_from_file_location("jarvis_schemas", _SCHEMAS_PATH)
_MOD = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_MOD)
ChatRequest = _MOD.ChatRequest
ChatResponse = _MOD.ChatResponse
VoiceRequest = _MOD.VoiceRequest


class TestApiSchemas(unittest.TestCase):
    def test_chat_request_valid(self):
        req = ChatRequest(message="What time is it?", conversation_id="conv-1")
        self.assertEqual(req.message, "What time is it?")
        self.assertEqual(req.conversation_id, "conv-1")

    def test_chat_request_empty_rejected(self):
        with self.assertRaises(ValidationError):
            ChatRequest(message="")

    def test_chat_response_defaults(self):
        resp = ChatResponse(
            response="It is noon.",
            conversation_id="conv-1",
            model_used="llama3",
            timestamp="2026-01-01T12:00:00",
        )
        self.assertTrue(resp.success)
        self.assertIsNone(resp.metadata)

    def test_voice_request_defaults(self):
        v = VoiceRequest()
        self.assertTrue(v.use_microphone)
        self.assertTrue(v.speak_response)


if __name__ == "__main__":
    unittest.main()
