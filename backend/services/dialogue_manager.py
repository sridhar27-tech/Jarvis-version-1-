from typing import Dict, List
from backend.services.character_context import CharacterContext
from backend.data.character_responses import CHARACTER_RESPONSES

class DialogueManager:
    def __init__(self):
        self.context = CharacterContext()
        self.conversation_history = []
    
    def process_message(self, user_input: str) -> Dict:
        character = self.context.char_manager.current_character
        
        # Add to conversation history
        self.conversation_history.append({
            'role': 'user',
            'content': user_input
        })
        
        # Get character-specific system prompt
        system_prompt = self.context.get_system_prompt()
        
        # Generate response (this would integrate with your AI model)
        response_text = self._generate_response(user_input, system_prompt)
        
        # Format response with character context
        formatted_response = self.context.format_response(
            response_text, 
            response_type='default'
        )
        
        self.conversation_history.append({
            'role': 'assistant',
            'content': response_text
        })
        
        return formatted_response
    
    def _generate_response(self, user_input: str, system_prompt: str) -> str:
        # Placeholder for AI model integration
        # In production, this would call OpenAI, local model, etc.
        return f"Processing your request: {user_input}"
    
    def get_greeting(self) -> str:
        character = self.context.char_manager.current_character
        greeting = self.context.get_response_template('greeting')
        
        import datetime
        hour = datetime.datetime.now().hour
        time_of_day = 'morning' if hour < 12 else 'afternoon' if hour < 18 else 'evening'
        
        return greeting.format(time_of_day=time_of_day)
    
    def reset_conversation(self):
        self.conversation_history = []
