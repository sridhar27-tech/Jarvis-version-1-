"""
Reminder Skill for JARVIS v2.1
Creates interval reminders using JARVIS TaskScheduler.
"""

import re
from typing import Any, Dict, Optional
from .base_skill import BaseSkill
from core.scheduler import task_scheduler


class ReminderSkill(BaseSkill):
    """Skill for scheduling quick reminders."""

    def __init__(self):
        super().__init__(
            name="reminder",
            description="Schedule recurring or interval reminders",
            triggers=["remind me", "set reminder", "list reminders"],
        )

    def can_handle(self, query: str) -> bool:
        lower = query.lower()
        return any(t in lower for t in self.triggers)

    def execute(self, query: str, context: Optional[Dict[str, Any]] = None) -> str:
        lower = query.lower()
        if "list reminders" in lower:
            jobs = task_scheduler.list_jobs()
            if not jobs:
                return "No active reminders."
            return "Active reminders: " + ", ".join(f"{j['name']} (every {j['interval_seconds']}s)" for j in jobs)

        match = re.search(r"every\s+(\d+)\s*(s|sec|seconds|m|min|minutes)?", lower)
        seconds = 60
        if match:
            val = int(match.group(1))
            unit = match.group(2) or "s"
            seconds = val * 60 if unit.startswith("m") else val

        job = task_scheduler.add_job(name=query.strip()[:80], interval_seconds=seconds)
        return f"Reminder scheduled (id={job.job_id}) every {seconds}s."
