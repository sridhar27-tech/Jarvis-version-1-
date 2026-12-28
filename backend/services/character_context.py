from backend.data.personality_prompts import PERSONALITY_PROMPTS
from backend.data.character_responses import CHARACTER_RESPONSES
from backend.services.character_manager import CharacterManager

class CharacterContext:
    def __init__(self):
        self.char_manager = CharacterManager()
    
    def get_system_prompt(self) -> str:
        current = self.char_manager.current_character
        return PERSONALITY_PROMPTS.get(current, PERSONALITY_PROMPTS['jarvis'])
    
    def get_response_template(self, response_type: str) -> str:
        current = self.char_manager.current_character
        templates = CHARACTER_RESPONSES.get(current, CHARACTER_RESPONSES['jarvis'])
        return templates.get(response_type, '')
    
    def format_response(self, text: str, response_type: str = 'default') -> dict:
        current_char = self.char_manager.get_current_character()
        return {
            'text': text,
            'character': current_char['name'],
            'voice_type': current_char['voice_type'],
            'color_theme': current_char['color_theme']
        }
