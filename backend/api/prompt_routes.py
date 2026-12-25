"""
Prompt Templates REST API Routes for JARVIS v2.1
"""

from typing import Any, Dict, Optional
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field
from core.prompt_library import prompt_library

router = APIRouter(prefix="/api/prompts", tags=["System"])


class CreatePromptRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=100)
    category: str = Field(default="general", max_length=50)
    template: str = Field(..., min_length=1)


class RenderPromptRequest(BaseModel):
    values: Dict[str, Any] = Field(default_factory=dict)


@router.get("")
async def list_prompts(category: Optional[str] = Query(default=None)):
    """List saved prompt templates."""
    return {"prompts": prompt_library.list_all(category=category)}


@router.post("")
async def create_prompt(request: CreatePromptRequest):
    """Create a new prompt template."""
    created = prompt_library.create(request.title, request.category, request.template)
    return created.to_dict()


@router.post("/{template_id}/render")
async def render_prompt(template_id: str, request: RenderPromptRequest):
    """Render a prompt template with variable substitutions."""
    tpl = prompt_library.get(template_id)
    if tpl is None:
        raise HTTPException(status_code=404, detail="Prompt template not found")
    return {"template_id": template_id, "rendered": tpl.render(request.values)}


@router.delete("/{template_id}")
async def delete_prompt(template_id: str):
    """Delete a prompt template."""
    if not prompt_library.delete(template_id):
        raise HTTPException(status_code=404, detail="Prompt template not found")
    return {"deleted": True, "template_id": template_id}
