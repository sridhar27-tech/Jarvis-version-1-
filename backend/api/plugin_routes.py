"""
Plugin Management REST API Routes for JARVIS v2.1
"""

from fastapi import APIRouter, HTTPException
from core.plugin_manager import plugin_manager

router = APIRouter(prefix="/api/plugins", tags=["System"])


@router.get("")
async def list_plugins():
    """List all discovered/registered JARVIS plugins."""
    return {"plugins": plugin_manager.list_plugins()}


@router.post("/reload")
async def reload_plugins():
    """Rediscover and reload plugins from disk."""
    plugins = plugin_manager.reload_all()
    return {"reloaded": len(plugins), "plugins": plugins}


@router.post("/{plugin_name}/enable")
async def enable_plugin(plugin_name: str):
    """Enable a registered plugin."""
    updated = plugin_manager.set_enabled(plugin_name, True)
    if updated is None:
        raise HTTPException(status_code=404, detail=f"Plugin '{plugin_name}' not found")
    return updated


@router.post("/{plugin_name}/disable")
async def disable_plugin(plugin_name: str):
    """Disable a registered plugin."""
    updated = plugin_manager.set_enabled(plugin_name, False)
    if updated is None:
        raise HTTPException(status_code=404, detail=f"Plugin '{plugin_name}' not found")
    return updated
