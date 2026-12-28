from datetime import datetime
from typing import List, Dict

class InteractionHistory:
    def __init__(self, max_entries: int = 1000):
        self.max_entries = max_entries
        self.history = []
    
    def add_interaction(self, character: str, user_input: str, response: str):
        entry = {
            'character': character,
            'user_input': user_input,
            'response': response,
            'timestamp': datetime.utcnow().isoformat()
        }
        
        self.history.append(entry)
        
        # Keep only max_entries
        if len(self.history) > self.max_entries:
            self.history = self.history[-self.max_entries:]
    
    def get_history(self, character: str = None, limit: int = 50) -> List[Dict]:
        if character:
            filtered = [h for h in self.history if h['character'] == character]
            return filtered[-limit:]
        return self.history[-limit:]
    
    def get_statistics(self) -> Dict:
        total = len(self.history)
        by_character = {}
        
        for entry in self.history:
            char = entry['character']
            by_character[char] = by_character.get(char, 0) + 1
        
        return {
            'total_interactions': total,
            'by_character': by_character
        }
    
    def clear_history(self):
        self.history = []
