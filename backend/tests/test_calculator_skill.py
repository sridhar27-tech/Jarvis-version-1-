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
_CALC = _load("core.skills.calculator_skill", _SKILLS_DIR / "calculator_skill.py")
CalculatorSkill = _CALC.CalculatorSkill
safe_eval_math = _CALC.safe_eval_math


class TestCalculatorSkill(unittest.TestCase):
    def test_safe_eval_and_skill(self):
        self.assertEqual(safe_eval_math("2 + 3 * 4"), 14.0)
        skill = CalculatorSkill()
        self.assertTrue(skill.can_handle("calculate 12 * 5"))
        self.assertIn("60", skill.execute("calculate 12 * 5"))

    def test_rejects_unsafe_code(self):
        with self.assertRaises(ValueError):
            safe_eval_math("__import__('os').system('echo hi')")


if __name__ == "__main__":
    unittest.main()
