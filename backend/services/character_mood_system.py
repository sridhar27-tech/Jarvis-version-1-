from enum import Enum
from typing import Dict

class Mood(Enum):
    NEUTRAL = 'neutral'
    HAPPY = 'happy'
    SERIOUS = 'serious'
    CONCERNED = 'concerned'

class CharacterMoodSystem:
    def __init__(self):
        self.current_moods = {
            'jarvis': Mood.NEUTRAL,
            'friday': Mood.HAPPY,
            'ultron': Mood.SERIOUS,
            'doom': Mood.SERIOUS
        }
    
    def set_mood(self, character: str, mood: Mood):
        if character in self.current_moods:
            self.current_moods[character] = mood
            return True
        return False
    
    def get_mood(self, character: str) -> Mood:
        return self.current_moods.get(character, Mood.NEUTRAL)
    
    def get_mood_modifier(self, character: str) -> Dict:
        mood = self.get_mood(character)
        modifiers = {
            Mood.HAPPY: {'speed': 1.1, 'pitch': 1.05},
            Mood.SERIOUS: {'speed': 0.95, 'pitch': 0.95},
            Mood.CONCERNED: {'speed': 1.0, 'pitch': 0.9},
            Mood.NEUTRAL: {'speed': 1.0, 'pitch': 1.0}
        }
        return modifiers.get(mood, modifiers[Mood.NEUTRAL])
