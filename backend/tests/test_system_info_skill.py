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
SystemInfoSkill = _load("core.skills.system_info_skill", _SKILLS_DIR / "system_info_skill.py").SystemInfoSkill


class TestSystemInfoSkill(unittest.TestCase):
    def test_telemetry_and_execute(self):
        skill = SystemInfoSkill()
        self.assertTrue(skill.can_handle("show system info"))
        telemetry = skill.get_telemetry()
        self.assertIn("cpu_cores", telemetry)
        self.assertGreaterEqual(telemetry["cpu_cores"], 1)
        output = skill.execute("system info")
        self.assertIn("Python", output)


if __name__ == "__main__":
    unittest.main()
