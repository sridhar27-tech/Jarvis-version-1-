import importlib.util
import pathlib
import sys
import tempfile
import types
import unittest

_SKILLS_DIR = pathlib.Path(__file__).resolve().parents[1] / "core" / "skills"
_core_pkg = types.ModuleType("core")
_core_pkg.__path__ = [str(_SKILLS_DIR.parent)]
sys.modules.setdefault("core", _core_pkg)
_skills_pkg = types.ModuleType("core.skills")
_skills_pkg.__path__ = [str(_SKILLS_DIR)]
sys.modules.setdefault("core.skills", _skills_pkg)


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


_load("core.skills.base_skill", _SKILLS_DIR / "base_skill.py")
NoteSkill = _load("core.skills.note_skill", _SKILLS_DIR / "note_skill.py").NoteSkill


class TestNoteSkill(unittest.TestCase):
    def test_add_and_list_notes(self):
        with tempfile.TemporaryDirectory() as tmp:
            notes_file = pathlib.Path(tmp) / "notes.md"
            skill = NoteSkill(notes_file=str(notes_file))
            self.assertTrue(skill.can_handle("save note: buy coffee"))
            saved = skill.execute("save note: buy coffee")
            self.assertIn("buy coffee", saved)
            listed = skill.execute("list notes")
            self.assertIn("buy coffee", listed)


if __name__ == "__main__":
    unittest.main()
