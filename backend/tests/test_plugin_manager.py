import importlib.util
import json
import pathlib
import tempfile
import unittest

_PATH = pathlib.Path(__file__).resolve().parents[1] / "core" / "plugin_manager.py"
_SPEC = importlib.util.spec_from_file_location("jarvis_plugin_manager", _PATH)
_MOD = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_MOD)
PluginManager = _MOD.PluginManager
PluginManifest = _MOD.PluginManifest


class TestPluginManager(unittest.TestCase):
    def test_register_enable_disable(self):
        mgr = PluginManager(plugins_dir="nonexistent")
        mgr.register(PluginManifest(name="weather-pro", version="1.2.0"))
        self.assertEqual(len(mgr.list_plugins()), 1)
        disabled = mgr.set_enabled("weather-pro", False)
        self.assertFalse(disabled["enabled"])
        enabled = mgr.set_enabled("weather-pro", True)
        self.assertTrue(enabled["enabled"])
        self.assertIsNone(mgr.set_enabled("missing", True))

    def test_discover_from_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            plugin_dir = pathlib.Path(tmp) / "hello"
            plugin_dir.mkdir()
            (plugin_dir / "manifest.json").write_text(
                json.dumps({"name": "hello", "version": "0.1.0", "description": "Hi"}),
                encoding="utf-8",
            )
            mgr = PluginManager(plugins_dir=tmp)
            found = mgr.discover()
            self.assertEqual(len(found), 1)
            self.assertEqual(found[0]["name"], "hello")


if __name__ == "__main__":
    unittest.main()
