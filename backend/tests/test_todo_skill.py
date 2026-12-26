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
TodoSkill = _load("core.skills.todo_skill", _SKILLS_DIR / "todo_skill.py").TodoSkill


class TestTodoSkill(unittest.TestCase):
    def test_add_list_complete(self):
        with tempfile.TemporaryDirectory() as tmp:
            skill = TodoSkill(todo_file=str(pathlib.Path(tmp) / "todos.json"))
            self.assertTrue(skill.can_handle("add todo: ship v2.2"))
            task = skill.add_task("ship v2.2")
            self.assertEqual(len(skill.list_tasks()), 1)
            self.assertTrue(skill.complete_task(task["id"]))
            self.assertIn("[x]", skill.execute("list todos"))


if __name__ == "__main__":
    unittest.main()
