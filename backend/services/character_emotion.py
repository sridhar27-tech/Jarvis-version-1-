class CharacterEmotion:
    EMOTIONS = {
        'jarvis': ['calm', 'analytical', 'concerned', 'satisfied'],
        'friday': ['excited', 'amused', 'focused', 'playful'],
        'ultron': ['contemptuous', 'philosophical', 'menacing', 'triumphant'],
        'doom': ['imperious', 'confident', 'dismissive', 'commanding']
    }
    
    @staticmethod
    def get_emotion_range(character: str):
        return CharacterEmotion.EMOTIONS.get(character, [])
