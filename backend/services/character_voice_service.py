import pyttsx3
import json

class CharacterVoiceService:
    def __init__(self):
        self.engine = pyttsx3.init()
        with open('config/audio_profiles.json', 'r') as f:
            self.profiles = json.load(f)
    
    def configure_voice(self, character: str):
        profile = self.profiles.get(character, self.profiles['jarvis'])
        audio = profile['audio_profile']
        
        # Set voice properties
        voices = self.engine.getProperty('voices')
        self.engine.setProperty('rate', audio['speech_rate'] * 150)
        
        # Adjust pitch if possible
        if character == 'friday':
            self.engine.setProperty('voice', voices[1].id)  # Female voice
        else:
            self.engine.setProperty('voice', voices[0].id)  # Male voice
    
    def speak(self, text: str, character: str):
        self.configure_voice(character)
        self.engine.say(text)
        self.engine.runAndWait()
    
    def save_to_file(self, text: str, character: str, filename: str):
        self.configure_voice(character)
        self.engine.save_to_file(text, filename)
        self.engine.runAndWait()
