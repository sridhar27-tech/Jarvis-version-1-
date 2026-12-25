"""
Observability Metrics & Detailed Health REST API Routes for JARVIS v2.1
"""

import platform
from fastapi import APIRouter
from core.metrics import metrics_collector
from core.cache import cache_manager
from core.scheduler import task_scheduler
from core.plugin_manager import plugin_manager

router = APIRouter(prefix="/api", tags=["System"])


@router.get("/metrics")
async def get_metrics():
    """Return request, error, and latency metrics."""
    return metrics_collector.snapshot()


@router.get("/health/detailed")
async def detailed_health():
    """Return detailed subsystem health, cache, scheduler, and plugin counts."""
    return {
        "status": "healthy",
        "version": "2.1.0",
        "python_version": platform.python_version(),
        "platform": platform.system(),
        "cache": cache_manager.stats(),
        "scheduled_jobs": len(task_scheduler.list_jobs()),
        "plugins_loaded": len(plugin_manager.list_plugins()),
    }
