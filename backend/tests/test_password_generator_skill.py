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


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


_load("core.skills.base_skill", _SKILLS_DIR / "base_skill.py")
PasswordGeneratorSkill = _load(
    "core.skills.password_generator_skill", _SKILLS_DIR / "password_generator_skill.py"
).PasswordGeneratorSkill


class TestPasswordGeneratorSkill(unittest.TestCase):
    def test_generate_password(self):
        skill = PasswordGeneratorSkill()
        self.assertTrue(skill.can_handle("generate password 20"))
        pw = skill.generate(20)
        self.assertEqual(len(pw), 20)
        self.assertIn("Generated password", skill.execute("generate password 12"))


if __name__ == "__main__":
    unittest.main()
