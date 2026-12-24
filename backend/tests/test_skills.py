import importlib.util
import pathlib
import sys
import types
import unittest

_SKILLS_DIR = pathlib.Path(__file__).resolve().parents[1] / "core" / "skills"

_core_pkg = types.ModuleType("core")
_core_pkg.__path__ = [str(_SKILLS_DIR.parent)]
sys.modules.setdefault("core", _core_pkg)

_skills_pkg = types.ModuleType("core.skills")
_skills_pkg.__path__ = [str(_SKILLS_DIR)]
sys.modules.setdefault("core.skills", _skills_pkg)


def _load(full_name, path):
    spec = importlib.util.spec_from_file_location(full_name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[full_name] = mod
    spec.loader.exec_module(mod)
    return mod


_load("core.skills.base_skill", _SKILLS_DIR / "base_skill.py")
TimeSkill = _load("core.skills.time_skill", _SKILLS_DIR / "time_skill.py").TimeSkill
GreetSkill = _load("core.skills.greet", _SKILLS_DIR / "greet.py").GreetSkill


class TestCoreSkills(unittest.TestCase):
    def test_time_skill_matches_and_executes(self):
        skill = TimeSkill()
        self.assertTrue(skill.can_handle("What time is it right now?"))
        result = skill.execute("What time is it?")
        self.assertIsInstance(result, str)
        self.assertTrue(len(result) > 0)

    def test_greet_skill_matches_and_executes(self):
        skill = GreetSkill()
        self.assertTrue(skill.can_handle("Hello Jarvis"))
        result = skill.execute("Hello Jarvis")
        self.assertIsInstance(result, str)
        self.assertTrue(len(result) > 0)


if __name__ == "__main__":
    unittest.main()
