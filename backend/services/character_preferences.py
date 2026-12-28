class CharacterPreferences:
    def __init__(self):
        self.preferences = {}
    
    def set_preference(self, user_id: str, character: str, settings: dict):
        if user_id not in self.preferences:
            self.preferences[user_id] = {}
        self.preferences[user_id][character] = settings
    
    def get_preference(self, user_id: str, character: str):
        return self.preferences.get(user_id, {}).get(character, {})
