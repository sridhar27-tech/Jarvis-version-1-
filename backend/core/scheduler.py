"""
Lightweight Background Task Scheduler for JARVIS v2.1
Supports interval jobs, pause/resume, and manual trigger execution.
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
import threading
from typing import Any, Callable, Dict, List, Optional
import uuid


@dataclass
class ScheduledJob:
    job_id: str
    name: str
    interval_seconds: int
    callback: Optional[Callable[[], Any]] = None
    paused: bool = False
    run_count: int = 0
    created_at: datetime = field(default_factory=datetime.utcnow)
    last_run_at: Optional[datetime] = None
    next_run_at: Optional[datetime] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "job_id": self.job_id,
            "name": self.name,
            "interval_seconds": self.interval_seconds,
            "paused": self.paused,
            "run_count": self.run_count,
            "created_at": self.created_at.isoformat(),
            "last_run_at": self.last_run_at.isoformat() if self.last_run_at else None,
            "next_run_at": self.next_run_at.isoformat() if self.next_run_at else None,
        }


class TaskScheduler:
    """Thread-safe in-memory task scheduler."""

    def __init__(self):
        self._lock = threading.RLock()
        self._jobs: Dict[str, ScheduledJob] = {}

    def add_job(
        self,
        name: str,
        interval_seconds: int,
        callback: Optional[Callable[[], Any]] = None,
    ) -> ScheduledJob:
        if interval_seconds <= 0:
            raise ValueError("interval_seconds must be positive")
        job_id = str(uuid.uuid4())[:8]
        now = datetime.utcnow()
        job = ScheduledJob(
            job_id=job_id,
            name=name,
            interval_seconds=interval_seconds,
            callback=callback,
            next_run_at=now + timedelta(seconds=interval_seconds),
        )
        with self._lock:
            self._jobs[job_id] = job
        return job

    def list_jobs(self) -> List[Dict[str, Any]]:
        with self._lock:
            return [job.to_dict() for job in self._jobs.values()]

    def pause_job(self, job_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            job = self._jobs.get(job_id)
            if not job:
                return None
            job.paused = True
            return job.to_dict()

    def resume_job(self, job_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            job = self._jobs.get(job_id)
            if not job:
                return None
            job.paused = False
            job.next_run_at = datetime.utcnow() + timedelta(seconds=job.interval_seconds)
            return job.to_dict()

    def delete_job(self, job_id: str) -> bool:
        with self._lock:
            return self._jobs.pop(job_id, None) is not None

    def run_pending(self, now: Optional[datetime] = None) -> int:
        """Execute all unpaused jobs whose next_run_at <= now."""
        current = now or datetime.utcnow()
        executed = 0
        with self._lock:
            for job in self._jobs.values():
                if job.paused or job.next_run_at is None:
                    continue
                if current >= job.next_run_at:
                    if job.callback:
                        job.callback()
                    job.run_count += 1
                    job.last_run_at = current
                    job.next_run_at = current + timedelta(seconds=job.interval_seconds)
                    executed += 1
        return executed


task_scheduler = TaskScheduler()
