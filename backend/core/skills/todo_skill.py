"""
Todo Skill for JARVIS v2.2
Simple JSON-backed task list management.
"""

import json
from pathlib import Path
from typing import Any, Dict, List, Optional
import uuid
from .base_skill import BaseSkill


class TodoSkill(BaseSkill):
    """Skill for managing persistent TODO items."""

    def __init__(self, todo_file: Optional[str] = None):
        super().__init__()
        self.triggers = ["add todo", "list todos", "complete todo", "my tasks"]
        self.todo_path = Path(todo_file) if todo_file else Path("data/todos.json")

    def can_handle(self, query: str) -> bool:
        lower = query.lower()
        return any(t in lower for t in self.triggers)

    def _load(self) -> List[Dict[str, Any]]:
        if not self.todo_path.exists():
            return []
        try:
            return json.loads(self.todo_path.read_text(encoding="utf-8"))
        except Exception:
            return []

    def _save(self, items: List[Dict[str, Any]]) -> None:
        self.todo_path.parent.mkdir(parents=True, exist_ok=True)
        self.todo_path.write_text(json.dumps(items, indent=2), encoding="utf-8")

    def add_task(self, title: str) -> Dict[str, Any]:
        items = self._load()
        task = {"id": str(uuid.uuid4())[:6], "title": title.strip(), "done": False}
        items.append(task)
        self._save(items)
        return task

    def list_tasks(self) -> List[Dict[str, Any]]:
        return self._load()

    def complete_task(self, task_id: str) -> bool:
        items = self._load()
        for item in items:
            if item["id"] == task_id:
                item["done"] = True
                self._save(items)
                return True
        return False

    def execute(self, query: str, context: Optional[Dict[str, Any]] = None) -> str:
        lower = query.lower()
        if "list todos" in lower or "my tasks" in lower:
            items = self.list_tasks()
            if not items:
                return "Your todo list is empty."
            return "\n".join(f"[{'x' if t['done'] else ' '}] {t['id']}: {t['title']}" for t in items)
        if "add todo" in lower:
            title = query[lower.index("add todo") + len("add todo") :].lstrip(" :-")
            if title:
                task = self.add_task(title)
                return f"Added task {task['id']}: {task['title']}"
        return "Try 'add todo: <task>' or 'list todos'."
