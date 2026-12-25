"""
Scheduled Tasks REST API Routes for JARVIS v2.1
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from core.scheduler import task_scheduler

router = APIRouter(prefix="/api/scheduler", tags=["System"])


class CreateJobRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    interval_seconds: int = Field(..., ge=1, le=86400)


@router.get("/jobs")
async def list_jobs():
    """List all scheduled background jobs."""
    return {"jobs": task_scheduler.list_jobs()}


@router.post("/jobs")
async def create_job(request: CreateJobRequest):
    """Create a new interval job."""
    job = task_scheduler.add_job(name=request.name, interval_seconds=request.interval_seconds)
    return job.to_dict()


@router.post("/jobs/{job_id}/pause")
async def pause_job(job_id: str):
    """Pause an active scheduled job."""
    updated = task_scheduler.pause_job(job_id)
    if updated is None:
        raise HTTPException(status_code=404, detail="Job not found")
    return updated


@router.post("/jobs/{job_id}/resume")
async def resume_job(job_id: str):
    """Resume a paused scheduled job."""
    updated = task_scheduler.resume_job(job_id)
    if updated is None:
        raise HTTPException(status_code=404, detail="Job not found")
    return updated


@router.delete("/jobs/{job_id}")
async def delete_job(job_id: str):
    """Delete a scheduled job."""
    if not task_scheduler.delete_job(job_id):
        raise HTTPException(status_code=404, detail="Job not found")
    return {"deleted": True, "job_id": job_id}
