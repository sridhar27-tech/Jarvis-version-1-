import json
from typing import Dict, Optional

class CharacterManager:
    def __init__(self, config_path='config/characters.json'):
        with open(config_path, 'r') as f:
            self.config = json.load(f)
        self.current_character = self.config['default_character']
    
    def get_character(self, name: str) -> Optional[Dict]:
        return self.config['characters'].get(name.lower())
    
    def set_character(self, name: str) -> bool:
        if name.lower() in self.config['characters']:
            self.current_character = name.lower()
            return True
        return False
    
    def get_current_character(self) -> Dict:
        return self.config['characters'][self.current_character]
    
    def list_characters(self) -> list:
        return list(self.config['characters'].keys())
