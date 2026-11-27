"""
JARVIS Voice Module
Handles voice input (speech recognition) and output (text-to-speech).
"""

import speech_recognition as sr
import pyttsx3
from typing import Optional
from config import settings
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class VoiceEngine:
    """Voice input/output engine for JARVIS"""
    
    def __init__(self):
        """Initialize voice engine with TTS and speech recognition"""
        self.recognizer = sr.Recognizer()
        self.tts_engine = None
        self._init_tts()
        self._configure_recognition()
    
    def _init_tts(self):
        """Initialize text-to-speech engine"""
        try:
            self.tts_engine = pyttsx3.init()
            
            # Configure voice properties
            self.tts_engine.setProperty('rate', settings.VOICE_RATE)
            self.tts_engine.setProperty('volume', settings.VOICE_VOLUME)
            
            # Try to set a male voice if available
            voices = self.tts_engine.getProperty('voices')
            for voice in voices:
                if 'male' in voice.name.lower() and 'female' not in voice.name.lower():
                    self.tts_engine.setProperty('voice', voice.id)
                    logger.info(f"Selected voice: {voice.name}")
                    break
            
            logger.info("Text-to-speech engine initialized")
            
        except Exception as e:
            logger.error(f"Failed to initialize TTS engine: {e}")
            self.tts_engine = None
    
    def _configure_recognition(self):
        """Configure speech recognition parameters"""
        self.recognizer.energy_threshold = settings.SPEECH_ENERGY_THRESHOLD
        self.recognizer.pause_threshold = settings.SPEECH_PAUSE_THRESHOLD
        self.recognizer.dynamic_energy_threshold = True
        logger.info("Speech recognition configured")
    
    def listen(self, timeout: Optional[int] = None, phrase_time_limit: Optional[int] = None) -> Optional[str]:
        """
        Listen to microphone and convert speech to text.
        
        Args:
            timeout: Maximum time to wait for speech to start (seconds)
            phrase_time_limit: Maximum time for the phrase (seconds)
            
        Returns:
            str: Transcribed text or None if recognition failed
        """
        timeout = timeout or settings.SPEECH_TIMEOUT
        phrase_time_limit = phrase_time_limit or settings.SPEECH_PHRASE_TIMEOUT
        
        try:
            with sr.Microphone() as source:
                logger.info("Listening... Speak now.")
                
                # Adjust for ambient noise
                logger.info("Adjusting for ambient noise... Please wait.")
                self.recognizer.adjust_for_ambient_noise(source, duration=1)
                
                # Listen for audio
                audio = self.recognizer.listen(
                    source,
                    timeout=timeout,
                    phrase_time_limit=phrase_time_limit
                )
                
                logger.info("Processing speech...")
                
                # Recognize speech using Google Speech Recognition
                text = self.recognizer.recognize_google(audio)
                logger.info(f"Recognized: {text}")
                return text
                
        except sr.WaitTimeoutError:
            logger.warning("Listening timed out - no speech detected")
            return None
            
        except sr.UnknownValueError:
            logger.warning("Could not understand audio")
            return None
            
        except sr.RequestError as e:
            logger.error(f"Speech recognition service error: {e}")
            return None
            
        except Exception as e:
            logger.error(f"Error during speech recognition: {e}")
            return None
    
    def speak(self, text: str) -> bool:
        """
        Convert text to speech and play it.
        
        Args:
            text: Text to speak
            
        Returns:
            bool: Success status
        """
        if not self.tts_engine:
            logger.error("TTS engine not available")
            return False
        
        try:
            logger.info(f"Speaking: {text[:50]}...")
            self.tts_engine.say(text)
            self.tts_engine.runAndWait()
            return True
            
        except Exception as e:
            logger.error(f"Error during text-to-speech: {e}")
            return False
    
    def test_microphone(self) -> bool:
        """
        Test if microphone is available and working.
        
        Returns:
            bool: Microphone availability status
        """
        try:
            with sr.Microphone() as source:
                logger.info("Microphone test: OK")
                return True
        except Exception as e:
            logger.error(f"Microphone test failed: {e}")
            return False
    
    def test_speaker(self) -> bool:
        """
        Test if speaker/TTS is available and working.
        
        Returns:
            bool: Speaker availability status
        """
        try:
            if not self.tts_engine:
                return False
            
            self.speak("Speaker test successful")
            return True
            
        except Exception as e:
            logger.error(f"Speaker test failed: {e}")
            return False
    
    def get_available_voices(self) -> list:
        """
        Get list of available TTS voices.
        
        Returns:
            list: Available voice information
        """
        if not self.tts_engine:
            return []
        
        try:
            voices = self.tts_engine.getProperty('voices')
            return [
                {
                    "id": voice.id,
                    "name": voice.name,
                    "languages": voice.languages,
                    "gender": voice.gender
                }
                for voice in voices
            ]
        except Exception as e:
            logger.error(f"Error getting voices: {e}")
            return []
    
    def set_voice(self, voice_id: str) -> bool:
        """
        Set TTS voice by ID.
        
        Args:
            voice_id: Voice identifier
            
        Returns:
            bool: Success status
        """
        if not self.tts_engine:
            return False
        
        try:
            self.tts_engine.setProperty('voice', voice_id)
            logger.info(f"Voice changed to: {voice_id}")
            return True
        except Exception as e:
            logger.error(f"Error setting voice: {e}")
            return False
    
    def set_rate(self, rate: int) -> bool:
        """
        Set speech rate.
        
        Args:
            rate: Speech rate (words per minute)
            
        Returns:
            bool: Success status
        """
        if not self.tts_engine:
            return False
        
        try:
            self.tts_engine.setProperty('rate', rate)
            logger.info(f"Speech rate changed to: {rate}")
            return True
        except Exception as e:
            logger.error(f"Error setting rate: {e}")
            return False

# Global voice engine instance
voice_engine = VoiceEngine()
