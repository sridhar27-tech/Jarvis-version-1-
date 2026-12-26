import importlib.util
import pathlib
import unittest

_PATH = pathlib.Path(__file__).resolve().parents[1] / "core" / "conversation_tagger.py"
_SPEC = importlib.util.spec_from_file_location("jarvis_tagger", _PATH)
_MOD = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_MOD)
ConversationTagger = _MOD.ConversationTagger


class TestConversationTagger(unittest.TestCase):
    def test_tags_detection(self):
        tags = ConversationTagger.tag_text("Fix this Python docker API bug")
        self.assertIn("coding", tags)
        self.assertEqual(ConversationTagger.tag_text("hello there"), ["general"])


if __name__ == "__main__":
    unittest.main()
