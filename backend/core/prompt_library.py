"""
Prompt Template Library for JARVIS v2.1
Stores reusable prompt templates with {{variable}} interpolation.
"""

from dataclasses import dataclass, field
import re
from typing import Any, Dict, List, Optional
import uuid


@dataclass
class PromptTemplate:
    template_id: str
    title: str
    category: str
    template: str
    variables: List[str] = field(default_factory=list)

    def render(self, values: Optional[Dict[str, Any]] = None) -> str:
        ctx = values or {}
        rendered = self.template
        for key, val in ctx.items():
            rendered = rendered.replace(f"{{{{{key}}}}}", str(val))
        return rendered

    def to_dict(self) -> Dict[str, Any]:
        return {
            "template_id": self.template_id,
            "title": self.title,
            "category": self.category,
            "template": self.template,
            "variables": self.variables,
        }


class PromptLibrary:
    """In-memory prompt template catalog with built-in defaults."""

    def __init__(self):
        self._templates: Dict[str, PromptTemplate] = {}
        self._seed_defaults()

    def _seed_defaults(self) -> None:
        defaults = [
            ("Code Review", "engineering", "Review the following {{language}} code for bugs and performance:\n{{code}}"),
            ("Daily Standup", "productivity", "Summarize my tasks for {{date}}:\n{{notes}}"),
            ("Explain Concept", "learning", "Explain {{topic}} clearly for a {{level}} audience."),
            ("Bug Report", "engineering", "Write a concise bug report for {{component}} with steps: {{steps}}"),
        ]
        for title, cat, tpl in defaults:
            self.create(title=title, category=cat, template=tpl)

    @staticmethod
    def extract_variables(template: str) -> List[str]:
        return sorted(set(re.findall(r"\{\{(\w+)\}\}", template)))

    def create(self, title: str, category: str, template: str) -> PromptTemplate:
        tid = str(uuid.uuid4())[:8]
        item = PromptTemplate(
            template_id=tid,
            title=title,
            category=category,
            template=template,
            variables=self.extract_variables(template),
        )
        self._templates[tid] = item
        return item

    def list_all(self, category: Optional[str] = None) -> List[Dict[str, Any]]:
        items = list(self._templates.values())
        if category:
            items = [t for t in items if t.category.lower() == category.lower()]
        return [t.to_dict() for t in items]

    def get(self, template_id: str) -> Optional[PromptTemplate]:
        return self._templates.get(template_id)

    def delete(self, template_id: str) -> bool:
        return self._templates.pop(template_id, None) is not None


prompt_library = PromptLibrary()
