"""
Feature Flags REST API Routes for JARVIS v2.2
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from core.feature_flags import feature_flags

router = APIRouter(prefix="/api/flags", tags=["System"])


class SetFlagRequest(BaseModel):
    enabled: bool
    description: str = ""


@router.get("")
async def list_flags():
    """List all registered feature flags."""
    return {"flags": feature_flags.list_flags()}


@router.put("/{name}")
async def update_flag(name: str, request: SetFlagRequest):
    """Create or update a feature flag state."""
    return feature_flags.set_flag(name, request.enabled, request.description)


@router.delete("/{name}")
async def delete_flag(name: str):
    """Delete a feature flag."""
    if not feature_flags.delete_flag(name):
        raise HTTPException(status_code=404, detail="Feature flag not found")
    return {"deleted": True, "name": name}
