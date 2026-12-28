import re
from typing import Any

class DataSanitizer:
    @staticmethod
    def sanitize_string(value: str) -> str:
        # Remove potentially harmful characters
        return re.sub(r'[<>\"\'&]', '', value)
    
    @staticmethod
    def sanitize_dict(data: dict) -> dict:
        sanitized = {}
        for key, value in data.items():
            if isinstance(value, str):
                sanitized[key] = DataSanitizer.sanitize_string(value)
            else:
                sanitized[key] = value
        return sanitized
