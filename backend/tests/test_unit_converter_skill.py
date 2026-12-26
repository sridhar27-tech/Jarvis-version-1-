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
UnitConverterSkill = _load("core.skills.unit_converter_skill", _SKILLS_DIR / "unit_converter_skill.py").UnitConverterSkill


class TestUnitConverterSkill(unittest.TestCase):
    def test_conversions(self):
        skill = UnitConverterSkill()
        self.assertTrue(skill.can_handle("convert 10 km to miles"))
        self.assertAlmostEqual(skill.convert(100, "c", "f"), 212.0)
        self.assertIn("6.2137", skill.execute("convert 10 km to miles"))


if __name__ == "__main__":
    unittest.main()
