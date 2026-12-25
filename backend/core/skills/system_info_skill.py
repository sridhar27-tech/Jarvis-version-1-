"""
System Info Skill for JARVIS v2.1
Reports OS, Python runtime, CPU count, and disk usage telemetry.
"""

import os
import platform
import shutil
from typing import Any, Dict, Optional
from .base_skill import BaseSkill


class SystemInfoSkill(BaseSkill):
    """Skill for reporting host system telemetry."""

    def __init__(self):
        super().__init__(
            name="system_info",
            description="Report OS, Python version, CPU cores, and disk usage",
            triggers=["system info", "disk space", "cpu cores", "os version", "host status"],
        )

    def can_handle(self, query: str) -> bool:
        lower = query.lower()
        return any(trigger in lower for trigger in self.triggers)

    def get_telemetry(self) -> Dict[str, Any]:
        disk = shutil.disk_usage(os.getcwd())
        return {
            "os": f"{platform.system()} {platform.release()}",
            "architecture": platform.machine(),
            "python_version": platform.python_version(),
            "cpu_cores": os.cpu_count() or 1,
            "disk_free_gb": round(disk.free / (1024 ** 3), 2),
            "disk_total_gb": round(disk.total / (1024 ** 3), 2),
        }

    def execute(self, query: str, context: Optional[Dict[str, Any]] = None) -> str:
        info = self.get_telemetry()
        return (
            f"System: {info['os']} ({info['architecture']}) | "
            f"Python {info['python_version']} | "
            f"CPU cores: {info['cpu_cores']} | "
            f"Disk free: {info['disk_free_gb']} GB / {info['disk_total_gb']} GB"
        )
