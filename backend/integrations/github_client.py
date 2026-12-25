"""
GitHub Integration Client for JARVIS v2.1
Fetches repository metadata, open issues/PRs summary, and formats status reports.
"""

import os
from typing import Any, Dict, Optional
import requests


class GitHubClient:
    """Lightweight GitHub REST API client."""

    BASE_URL = "https://api.github.com"

    def __init__(self, token: Optional[str] = None):
        self.token = token or os.getenv("GITHUB_TOKEN")

    def _headers(self) -> Dict[str, str]:
        headers = {"Accept": "application/vnd.github+json"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        return headers

    @staticmethod
    def format_repo_summary(data: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "full_name": data.get("full_name", ""),
            "description": data.get("description") or "",
            "stars": data.get("stargazers_count", 0),
            "forks": data.get("forks_count", 0),
            "open_issues": data.get("open_issues_count", 0),
            "default_branch": data.get("default_branch", "main"),
            "html_url": data.get("html_url", ""),
        }

    def get_repo(self, owner: str, repo: str, timeout: int = 10) -> Dict[str, Any]:
        resp = requests.get(
            f"{self.BASE_URL}/repos/{owner}/{repo}",
            headers=self._headers(),
            timeout=timeout,
        )
        resp.raise_for_status()
        return self.format_repo_summary(resp.json())


github_client = GitHubClient()
