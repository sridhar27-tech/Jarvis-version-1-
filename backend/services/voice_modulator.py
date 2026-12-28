import numpy as np
from scipy import signal

class VoiceModulator:
    def __init__(self):
        self.effects = {
            'jarvis': self.british_effect,
            'friday': self.irish_effect,
            'ultron': self.menacing_effect,
            'doom': self.authoritative_effect
        }
    
    def british_effect(self, audio_data):
        # Sophisticated, warm tone
        return {
            'pitch_shift': 0.95,
            'reverb': 0.2,
            'clarity': 1.1,
            'warmth': 1.15
        }
    
    def irish_effect(self, audio_data):
        # Bright, energetic tone
        return {
            'pitch_shift': 1.15,
            'reverb': 0.1,
            'clarity': 1.2,
            'energy': 1.25
        }
    
    def menacing_effect(self, audio_data):
        # Dark, intimidating tone
        return {
            'pitch_shift': 0.75,
            'reverb': 0.4,
            'distortion': 0.15,
            'darkness': 1.3
        }
    
    def authoritative_effect(self, audio_data):
        # Commanding, powerful tone
        return {
            'pitch_shift': 0.85,
            'reverb': 0.3,
            'clarity': 1.3,
            'power': 1.4
        }
    
    def apply_effect(self, audio_data, character: str):
        effect_func = self.effects.get(character, self.british_effect)
        return effect_func(audio_data)
