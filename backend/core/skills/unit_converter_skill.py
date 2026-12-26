"""
Unit Converter Skill for JARVIS v2.2
Converts length, weight, and temperature units.
"""

import re
from typing import Any, Dict, Optional
from .base_skill import BaseSkill


class UnitConverterSkill(BaseSkill):
    """Skill for common unit conversions."""

    def __init__(self):
        super().__init__()
        self.triggers = ["convert ", "to km", "to miles", "to kg", "to lb", "to fahrenheit", "to celsius"]

    def can_handle(self, query: str) -> bool:
        lower = query.lower()
        return any(t in lower for t in self.triggers)

    @staticmethod
    def convert(value: float, from_unit: str, to_unit: str) -> Optional[float]:
        f, t = from_unit.lower(), to_unit.lower()
        if f == t:
            return value
        pairs = {
            ("km", "miles"): lambda v: v * 0.621371,
            ("miles", "km"): lambda v: v / 0.621371,
            ("kg", "lb"): lambda v: v * 2.20462,
            ("lb", "kg"): lambda v: v / 2.20462,
            ("c", "f"): lambda v: (v * 9 / 5) + 32,
            ("f", "c"): lambda v: (v - 32) * 5 / 9,
            ("celsius", "fahrenheit"): lambda v: (v * 9 / 5) + 32,
            ("fahrenheit", "celsius"): lambda v: (v - 32) * 5 / 9,
        }
        fn = pairs.get((f, t))
        return round(fn(value), 4) if fn else None

    def execute(self, query: str, context: Optional[Dict[str, Any]] = None) -> str:
        match = re.search(r"(-?\d+(?:\.\d+)?)\s*([a-zA-Z]+)\s+to\s+([a-zA-Z]+)", query.lower())
        if not match:
            return "Try: 'convert 10 km to miles' or 'convert 100 c to f'."
        val = float(match.group(1))
        src, dst = match.group(2), match.group(3)
        result = self.convert(val, src, dst)
        if result is None:
            return f"Conversion from {src} to {dst} is not supported."
        return f"{val} {src} = {result} {dst}"
