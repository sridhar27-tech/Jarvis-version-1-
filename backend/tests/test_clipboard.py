import importlib.util
import pathlib
import unittest

_PATH = pathlib.Path(__file__).resolve().parents[1] / "core" / "clipboard.py"
_SPEC = importlib.util.spec_from_file_location("jarvis_clipboard", _PATH)
_MOD = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_MOD)
ClipboardHistory = _MOD.ClipboardHistory


class TestClipboardHistory(unittest.TestCase):
    def test_add_list_clear(self):
        clip = ClipboardHistory(max_entries=2)
        clip.add("first")
        clip.add("second")
        clip.add("third")
        entries = clip.list_entries(limit=10)
        self.assertEqual(len(entries), 2)
        self.assertEqual(entries[0]["text"], "third")
        clip.clear()
        self.assertEqual(len(clip.list_entries()), 0)


if __name__ == "__main__":
    unittest.main()
