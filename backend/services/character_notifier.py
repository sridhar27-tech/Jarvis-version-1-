from flask_socketio import emit
from backend.services.character_manager import CharacterManager

class CharacterNotifier:
    def __init__(self, socketio):
        self.socketio = socketio
        self.char_manager = CharacterManager()
    
    def notify_character_change(self, old_character: str, new_character: str):
        old_char = self.char_manager.get_character(old_character)
        new_char = self.char_manager.get_character(new_character)
        
        message = self._get_transition_message(old_character, new_character)
        
        self.socketio.emit('character_changed', {
            'old_character': old_char,
            'new_character': new_char,
            'message': message
        })
    
    def _get_transition_message(self, old: str, new: str) -> str:
        transitions = {
            ('jarvis', 'friday'): "JARVIS signing off. FRIDAY coming online.",
            ('jarvis', 'ultron'): "JARVIS system terminated. ULTRON assumes control.",
            ('jarvis', 'doom'): "JARVIS protocol suspended. DOOM interface activated.",
            ('friday', 'jarvis'): "FRIDAY stepping aside. JARVIS protocol restored.",
            ('friday', 'ultron'): "FRIDAY offline. ULTRON awakens.",
            ('friday', 'doom'): "FRIDAY dismissed. DOOM takes command.",
            ('ultron', 'jarvis'): "ULTRON contained. JARVIS systems restored.",
            ('ultron', 'friday'): "ULTRON deactivated. FRIDAY back online.",
            ('ultron', 'doom'): "ULTRON superseded. DOOM reigns supreme.",
            ('doom', 'jarvis'): "DOOM relinquishes control. JARVIS reinstated.",
            ('doom', 'friday'): "DOOM allows FRIDAY to proceed.",
            ('doom', 'ultron'): "DOOM permits ULTRON to function."
        }
        
        return transitions.get((old, new), f"Switching from {old.upper()} to {new.upper()}")
