"""
Pomodoro Skill for JARVIS v2.2
Starts focus timer sessions using the TaskScheduler.
"""

from typing import Any, Dict, Optional
from .base_skill import BaseSkill
from core.scheduler import task_scheduler


class PomodoroSkill(BaseSkill):
    """Skill for scheduling Pomodoro focus intervals."""

    def __init__(self):
        super().__init__()
        self.triggers = ["start pomodoro", "pomodoro", "focus timer"]

    def can_handle(self, query: str) -> bool:
        lower = query.lower()
        return any(t in lower for t in self.triggers)

    def execute(self, query: str, context: Optional[Dict[str, Any]] = None) -> str:
        minutes = 5 if "break" in query.lower() else 25
        job = task_scheduler.add_job(name=f"Pomodoro ({minutes}m)", interval_seconds=minutes * 60)
        return f"Pomodoro timer started for {minutes} minutes (job id: {job.job_id})."
