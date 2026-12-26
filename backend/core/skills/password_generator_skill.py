"""
Password Generator Skill for JARVIS v2.2
Generates cryptographically strong passwords using Python's secrets module.
"""

import re
import secrets
import string
from typing import Any, Dict, Optional
from .base_skill import BaseSkill


class PasswordGeneratorSkill(BaseSkill):
    """Skill for generating secure random passwords."""

    def __init__(self):
        super().__init__()
        self.triggers = ["generate password", "create password", "random password"]

    def can_handle(self, query: str) -> bool:
        lower = query.lower()
        return any(t in lower for t in self.triggers)

    @staticmethod
    def generate(length: int = 16, include_symbols: bool = True) -> str:
        safe_length = max(8, min(128, length))
        alphabet = string.ascii_letters + string.digits
        if include_symbols:
            alphabet += "!@#$%^&*()-_=+"
        return "".join(secrets.choice(alphabet) for _ in range(safe_length))

    def execute(self, query: str, context: Optional[Dict[str, Any]] = None) -> str:
        match = re.search(r"(\d+)", query)
        length = int(match.group(1)) if match else 16
        return f"Generated password ({max(8, min(128, length))} chars): {self.generate(length)}"
