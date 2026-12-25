"""
Dynamic Plugin Manager for JARVIS v2.1
Discovers, validates, enables, disables, and reloads JARVIS plugins.
"""

from dataclasses import dataclass, field
import importlib.util
import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


@dataclass
class PluginManifest:
    name: str
    version: str = "1.0.0"
    description: str = ""
    author: str = "JARVIS Community"
    entry_point: str = "plugin.py"
    enabled: bool = True
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "version": self.version,
            "description": self.description,
            "author": self.author,
            "entry_point": self.entry_point,
            "enabled": self.enabled,
            "metadata": self.metadata,
        }


class PluginManager:
    """Manages JARVIS plugin manifests and loaded modules."""

    def __init__(self, plugins_dir: Optional[str] = None):
        self.plugins_dir = Path(plugins_dir) if plugins_dir else Path("plugins")
        self._manifests: Dict[str, PluginManifest] = {}
        self._modules: Dict[str, Any] = {}

    def register(self, manifest: PluginManifest) -> PluginManifest:
        self._manifests[manifest.name] = manifest
        return manifest

    def discover(self) -> List[Dict[str, Any]]:
        """Scan plugins_dir for subdirectories containing manifest.json."""
        if not self.plugins_dir.exists():
            return self.list_plugins()

        for item in self.plugins_dir.iterdir():
            manifest_path = item / "manifest.json"
            if item.is_dir() and manifest_path.exists():
                try:
                    data = json.loads(manifest_path.read_text(encoding="utf-8"))
                    manifest = PluginManifest(
                        name=data["name"],
                        version=data.get("version", "1.0.0"),
                        description=data.get("description", ""),
                        author=data.get("author", "JARVIS Community"),
                        entry_point=data.get("entry_point", "plugin.py"),
                        enabled=data.get("enabled", True),
                        metadata=data.get("metadata", {}),
                    )
                    self._manifests[manifest.name] = manifest
                    if manifest.enabled:
                        self._load_module(item, manifest)
                except Exception as exc:
                    logger.warning(f"Failed to load plugin manifest {manifest_path}: {exc}")
        return self.list_plugins()

    def _load_module(self, plugin_path: Path, manifest: PluginManifest) -> None:
        entry = plugin_path / manifest.entry_point
        if not entry.exists():
            return
        spec = importlib.util.spec_from_file_location(f"jarvis_plugin_{manifest.name}", entry)
        if spec and spec.loader:
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            self._modules[manifest.name] = mod

    def list_plugins(self) -> List[Dict[str, Any]]:
        return [m.to_dict() for m in self._manifests.values()]

    def set_enabled(self, name: str, enabled: bool) -> Optional[Dict[str, Any]]:
        manifest = self._manifests.get(name)
        if manifest is None:
            return None
        manifest.enabled = enabled
        if not enabled:
            self._modules.pop(name, None)
        else:
            plugin_path = self.plugins_dir / name
            if plugin_path.exists():
                self._load_module(plugin_path, manifest)
        return manifest.to_dict()

    def reload_all(self) -> List[Dict[str, Any]]:
        self._modules.clear()
        return self.discover()


plugin_manager = PluginManager()
