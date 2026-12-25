import importlib.util
import pathlib
import unittest

_PATH = pathlib.Path(__file__).resolve().parents[1] / "core" / "prompt_library.py"
_SPEC = importlib.util.spec_from_file_location("jarvis_prompt_library", _PATH)
_MOD = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_MOD)
PromptLibrary = _MOD.PromptLibrary


class TestPromptLibrary(unittest.TestCase):
    def test_create_render_and_delete(self):
        lib = PromptLibrary()
        initial = len(lib.list_all())
        self.assertGreaterEqual(initial, 4)

        tpl = lib.create("Greeting", "general", "Hello {{name}}, welcome to {{place}}!")
        self.assertEqual(tpl.variables, ["name", "place"])
        rendered = tpl.render({"name": "Tony", "place": "JARVIS"})
        self.assertEqual(rendered, "Hello Tony, welcome to JARVIS!")

        self.assertTrue(lib.delete(tpl.template_id))
        self.assertIsNone(lib.get(tpl.template_id))


if __name__ == "__main__":
    unittest.main()
