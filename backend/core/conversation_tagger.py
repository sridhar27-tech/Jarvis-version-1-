"""
Conversation Tagger for JARVIS v2.2
Automatically assigns topic tags to messages using keyword heuristics.
"""

from typing import Dict, List


_TAG_KEYWORDS: Dict[str, List[str]] = {
    "coding": ["python", "javascript", "bug", "error", "api", "git", "docker", "code", "react"],
    "productivity": ["todo", "task", "meeting", "calendar", "email", "schedule", "reminder"],
    "smart_home": ["light", "lights", "thermostat", "mqtt", "home assistant", "fan"],
    "weather": ["weather", "forecast", "temperature", "rain", "humidity"],
    "music": ["spotify", "song", "playlist", "music", "play", "pause"],
    "math": ["calculate", "compute", "convert", "unit", "equation"],
}


class ConversationTagger:
    """Keyword-based auto-tagger for JARVIS conversations."""

    @staticmethod
    def tag_text(text: str) -> List[str]:
        lower = (text or "").lower()
        tags = []
        for tag, keywords in _TAG_KEYWORDS.items():
            if any(kw in lower for kw in keywords):
                tags.append(tag)
        return sorted(tags) if tags else ["general"]


conversation_tagger = ConversationTagger()
