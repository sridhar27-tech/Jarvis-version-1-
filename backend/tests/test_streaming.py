import asyncio
import importlib.util
import pathlib
import unittest

_PATH = pathlib.Path(__file__).resolve().parents[1] / "core" / "streaming.py"
_SPEC = importlib.util.spec_from_file_location("jarvis_streaming", _PATH)
_MOD = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_MOD)
format_sse_event = _MOD.format_sse_event
chunk_text = _MOD.chunk_text
stream_text_as_sse = _MOD.stream_text_as_sse


class TestStreamingHelpers(unittest.TestCase):
    def test_format_and_chunk(self):
        frame = format_sse_event({"delta": "hi"}, event="token")
        self.assertIn("event: token", frame)
        self.assertIn('data: {"delta": "hi"}', frame)

        chunks = list(chunk_text("Hello world from JARVIS assistant", chunk_size=12))
        self.assertGreaterEqual(len(chunks), 2)

    def test_async_sse_generator(self):
        async def collect():
            return [item async for item in stream_text_as_sse("Hello JARVIS", model_used="llama3")]

        frames = asyncio.run(collect())
        self.assertTrue(frames[-1].startswith("event: done"))


if __name__ == "__main__":
    unittest.main()
