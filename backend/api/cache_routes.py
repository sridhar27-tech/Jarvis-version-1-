"""
Cache Management REST API Routes for JARVIS v2.0
"""

from fastapi import APIRouter
from core.cache import cache_manager

router = APIRouter(prefix="/api/cache", tags=["Cache"])


@router.get("/stats")
async def get_cache_stats():
    """Get current cache backend, key count, and hit/miss statistics."""
    return cache_manager.stats()


@router.delete("/clear")
async def clear_cache():
    """Flush all entries from the active cache backend."""
    cleared = cache_manager.clear()
    return {"cleared": cleared, "backend": cache_manager.backend_name}


@router.delete("/{key}")
async def delete_cache_key(key: str):
    """Invalidate a specific cache key."""
    deleted = cache_manager.delete(key)
    return {"key": key, "deleted": deleted}
