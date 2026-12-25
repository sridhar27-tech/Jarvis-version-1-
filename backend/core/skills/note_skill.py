"""
Note Skill for JARVIS v2.1
Saves and retrieves quick markdown notes in data/notes.md.
"""

from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional
from .base_skill import BaseSkill


class NoteSkill(BaseSkill):
    """Skill for creating and listing quick persistent notes."""

    def __init__(self, notes_file: Optional[str] = None):
        super().__init__(
            name="notes",
            description="Save and list quick markdown notes",
            triggers=["take a note", "save note", "add note", "list notes", "show notes"],
        )
        self.notes_path = Path(notes_file) if notes_file else Path("data/notes.md")

    def can_handle(self, query: str) -> bool:
        lower = query.lower()
        return any(t in lower for t in self.triggers)

    def add_note(self, text: str) -> str:
        self.notes_path.parent.mkdir(parents=True, exist_ok=True)
        stamp = datetime.utcnow().strftime("%Y-%m-%d %H:%M")
        entry = f"- [{stamp}] {text.strip()}\n"
        with self.notes_path.open("a", encoding="utf-8") as fh:
            fh.write(entry)
        return entry.strip()

    def list_notes(self) -> List[str]:
        if not self.notes_path.exists():
            return []
        return [line.strip() for line in self.notes_path.read_text(encoding="utf-8").splitlines() if line.strip()]

    def execute(self, query: str, context: Optional[Dict[str, Any]] = None) -> str:
        lower = query.lower()
        if "list notes" in lower or "show notes" in lower:
            notes = self.list_notes()
            if not notes:
                return "You have no saved notes yet."
            return "Saved notes:\n" + "\n".join(notes[-10:])

        for prefix in ["take a note", "save note", "add note"]:
            if prefix in lower:
                idx = lower.index(prefix) + len(prefix)
                content = query[idx:].lstrip(" :,-")
                if content:
                    saved = self.add_note(content)
                    return f"Note saved: {saved}"
        return "Please specify the note text after 'save note'."
