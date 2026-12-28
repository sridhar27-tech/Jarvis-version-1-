import re
from typing import List

class TextProcessor:
    @staticmethod
    def clean_text(text: str) -> str:
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text)
        return text.strip()
    
    @staticmethod
    def tokenize(text: str) -> List[str]:
        return text.split()
    
    @staticmethod
    def remove_special_chars(text: str) -> str:
        return re.sub(r'[^a-zA-Z0-9\s]', '', text)
