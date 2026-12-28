class VoicePitchController:
    def __init__(self):
        self.pitch_levels = {
            'jarvis': 0.9,
            'friday': 1.2,
            'ultron': 0.7,
            'doom': 0.85
        }
    
    def adjust_pitch(self, character: str, audio_data):
        pitch = self.pitch_levels.get(character, 1.0)
        return {'pitch': pitch, 'modified': True}
    
    def fine_tune(self, character: str, adjustment: float):
        if character in self.pitch_levels:
            self.pitch_levels[character] += adjustment
            return True
        return False
