import json
import os
from typing import Dict, Any

class CharacterStatePersistence:
    def __init__(self, state_file: str = 'data/character_states.json'):
        self.state_file = state_file
        self.ensure_data_dir()
    
    def ensure_data_dir(self):
        data_dir = os.path.dirname(self.state_file)
        if data_dir and not os.path.exists(data_dir):
            os.makedirs(data_dir)
    
    def save_state(self, character: str, state: Dict[str, Any]) -> bool:
        try:
            # Load existing states
            states = self.load_all_states()
            
            # Update character state
            states[character] = state
            
            # Save to file
            with open(self.state_file, 'w') as f:
                json.dump(states, f, indent=2)
            
            return True
        except Exception as e:
            print(f"Error saving state: {e}")
            return False
    
    def load_state(self, character: str) -> Dict[str, Any]:
        states = self.load_all_states()
        return states.get(character, {})
    
    def load_all_states(self) -> Dict[str, Dict]:
        if not os.path.exists(self.state_file):
            return {}
        
        try:
            with open(self.state_file, 'r') as f:
                return json.load(f)
        except:
            return {}
    
    def clear_state(self, character: str) -> bool:
        states = self.load_all_states()
        if character in states:
            del states[character]
            with open(self.state_file, 'w') as f:
                json.dump(states, f, indent=2)
            return True
        return False
