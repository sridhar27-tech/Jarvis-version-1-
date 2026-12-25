"""
GitHub Integration REST API Routes for JARVIS v2.1
"""

from fastapi import APIRouter, HTTPException
from integrations.github_client import github_client

router = APIRouter(prefix="/api/github", tags=["Integrations"])


@router.get("/status")
async def github_status():
    """Check GitHub integration configuration status."""
    return {"configured": bool(github_client.token), "base_url": github_client.BASE_URL}


@router.get("/repo/{owner}/{repo}")
async def get_repo_summary(owner: str, repo: str):
    """Fetch repository summary from GitHub."""
    try:
        return github_client.get_repo(owner, repo)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"GitHub API error: {exc}")
