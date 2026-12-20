"""
Wake Word Detection for JARVIS v2.0

Implements wake word detection using multiple backends:
- Porcupine (Picovoice) - primary, high-accuracy commercial solution
- Vosk - fallback, open-source solution
- Snowboy - legacy support (if available)

Supports custom wake words like "Hey JARVIS", "Computer", etc.
"""

import logging
import struct
import pyaudio
from typing import Optional, Callable
from threading import Thread, Event
from pathlib import Path
import os

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class WakeWordDetector:
    """
    Detects wake words from audio input to activate voice assistant.
    """
    
    def __init__(
        self,
        backend: str = "vosk",
        wake_word: str = "jarvis",
        sensitivity: float = 0.5,
        callback: Optional[Callable] = None
    ):
        """
        Initialize wake word detector.
        
        Args:
            backend: Detection backend ('porcupine', 'vosk', or 'snowboy')
            wake_word: Wake word to detect
            sensitivity: Detection sensitivity (0.0-1.0)
            callback: Function to call when wake word is detected
        """
        self.backend = backend
        self.wake_word = wake_word.lower()
        self.sensitivity = max(0.0, min(1.0, sensitivity))
        self.callback = callback
        
        self.is_listening = False
        self.stop_event = Event()
        self.listen_thread = None
        
        # Audio settings
        self.sample_rate = 16000
        self.frame_length = 512
        self.channels = 1
        
        # Detection engine
        self.detector = None
        self.audio_stream = None
        self.pyaudio_instance = None
        
        # Initialize backend
        self._init_backend()
    
    def _init_backend(self):
        """Initialize the selected detection backend"""
        try:
            if self.backend == "porcupine":
                self._init_porcupine()
            elif self.backend == "vosk":
                self._init_vosk()
            elif self.backend == "snowboy":
                self._init_snowboy()
            else:
                logger.warning(f"Unknown backend '{self.backend}', falling back to Vosk")
                self.backend = "vosk"
                self._init_vosk()
        except Exception as e:
            logger.error(f"Failed to initialize {self.backend} backend: {e}")
            # Try fallback to Vosk
            if self.backend != "vosk":
                logger.info("Attempting fallback to Vosk...")
                self.backend = "vosk"
                try:
                    self._init_vosk()
                except Exception as e2:
                    logger.error(f"Fallback also failed: {e2}")
                    self.detector = None
    
    def _init_porcupine(self):
        """
        Initialize Porcupine wake word detection.
        
        Requires: pip install pvporcupine
        Note: Porcupine requires an access key (free tier available)
        """
        try:
            import pvporcupine
            
            # Check for access key
            access_key = os.getenv("PORCUPINE_ACCESS_KEY")
            
            if not access_key:
                logger.warning("PORCUPINE_ACCESS_KEY not found in environment")
                raise ValueError("Porcupine requires an access key")
            
            # Map common wake words to Porcupine keywords
            keyword_mapping = {
                "jarvis": "jarvis",  # Custom keyword
                "computer": "computer",
                "alexa": "alexa",
                "hey google": "hey google",
                "ok google": "ok google",
                "hey siri": "hey siri"
            }
            
            keyword = keyword_mapping.get(self.wake_word, "jarvis")
            
            # Create Porcupine detector
            self.detector = pvporcupine.create(
                access_key=access_key,
                keywords=[keyword],
                sensitivities=[self.sensitivity]
            )
            
            self.sample_rate = self.detector.sample_rate
            self.frame_length = self.detector.frame_length
            
            logger.info(f"Porcupine initialized with keyword '{keyword}'")
            
        except ImportError:
            logger.error("pvporcupine not installed. Install with: pip install pvporcupine")
            raise
        except Exception as e:
            logger.error(f"Failed to initialize Porcupine: {e}")
            raise
    
    def _init_vosk(self):
        """
        Initialize Vosk wake word detection.
        
        Requires: pip install vosk
        """
        try:
            from vosk import Model, KaldiRecognizer
            import json
            
            # Path to Vosk model (small model for wake word detection)
            model_path = Path(__file__).parent.parent / "models" / "vosk-model-small-en-us-0.15"
            
            if not model_path.exists():
                logger.warning(f"Vosk model not found at {model_path}")
                logger.info("Please download from: https://alphacephei.com/vosk/models")
                logger.info("Extract to: backend/models/vosk-model-small-en-us-0.15")
                raise FileNotFoundError("Vosk model not found")
            
            # Load model
            model = Model(str(model_path))
            self.detector = KaldiRecognizer(model, self.sample_rate)
            
            # Configure for wake word detection (partial results)
            self.detector.SetMaxAlternatives(0)
            self.detector.SetWords(True)
            
            logger.info(f"Vosk initialized for wake word '{self.wake_word}'")
            
        except ImportError:
            logger.error("vosk not installed. Install with: pip install vosk")
            raise
        except Exception as e:
            logger.error(f"Failed to initialize Vosk: {e}")
            raise
    
    def _init_snowboy(self):
        """
        Initialize Snowboy wake word detection.
        
        Note: Snowboy is deprecated but kept for legacy support
        """
        logger.warning("Snowboy is deprecated. Consider using Porcupine or Vosk instead.")
        
        try:
            import snowboy.snowboydetect as snowboydetect
            
            # Path to Snowboy model
            model_path = Path(__file__).parent.parent / "models" / "jarvis.pmdl"
            
            if not model_path.exists():
                logger.error(f"Snowboy model not found at {model_path}")
                raise FileNotFoundError("Snowboy model not found")
            
            self.detector = snowboydetect.SnowboyDetect(
                resource_filename="",
                model_str=str(model_path)
            )
            
            self.detector.SetSensitivity(str(self.sensitivity))
            self.detector.SetAudioGain(1.0)
            
            logger.info("Snowboy initialized")
            
        except ImportError:
            logger.error("snowboy not installed")
            raise
        except Exception as e:
            logger.error(f"Failed to initialize Snowboy: {e}")
            raise
    
    def start_listening(self):
        """Start listening for wake word in background thread"""
        if self.is_listening:
            logger.warning("Already listening for wake word")
            return
        
        if not self.detector:
            logger.error("No detection backend initialized")
            return False
        
        self.is_listening = True
        self.stop_event.clear()
        
        # Start listening thread
        self.listen_thread = Thread(target=self._listen_loop, daemon=True)
        self.listen_thread.start()
        
        logger.info(f"Started listening for wake word '{self.wake_word}'")
        return True
    
    def stop_listening(self):
        """Stop listening for wake word"""
        if not self.is_listening:
            return
        
        self.is_listening = False
        self.stop_event.set()
        
        if self.listen_thread:
            self.listen_thread.join(timeout=2.0)
        
        if self.audio_stream:
            self.audio_stream.stop_stream()
            self.audio_stream.close()
            self.audio_stream = None
        
        logger.info("Stopped listening for wake word")
    
    def _listen_loop(self):
        """Main listening loop (runs in background thread)"""
        try:
            # Initialize PyAudio
            self.pyaudio_instance = pyaudio.PyAudio()
            
            self.audio_stream = self.pyaudio_instance.open(
                format=pyaudio.paInt16,
                channels=self.channels,
                rate=self.sample_rate,
                input=True,
                frames_per_buffer=self.frame_length,
                stream_callback=None
            )
            
            logger.info("Audio stream opened, listening for wake word...")
            
            while self.is_listening and not self.stop_event.is_set():
                # Read audio frame
                pcm = self.audio_stream.read(self.frame_length, exception_on_overflow=False)
                
                # Process with backend
                detected = False
                
                if self.backend == "porcupine":
                    detected = self._process_porcupine(pcm)
                elif self.backend == "vosk":
                    detected = self._process_vosk(pcm)
                elif self.backend == "snowboy":
                    detected = self._process_snowboy(pcm)
                
                # Handle detection
                if detected:
                    logger.info(f"Wake word '{self.wake_word}' detected!")
                    
                    if self.callback:
                        try:
                            self.callback()
                        except Exception as e:
                            logger.error(f"Error in wake word callback: {e}")
        
        except Exception as e:
            logger.error(f"Error in listen loop: {e}")
        
        finally:
            if self.audio_stream:
                self.audio_stream.stop_stream()
                self.audio_stream.close()
            
            if self.pyaudio_instance:
                self.pyaudio_instance.terminate()
    
    def _process_porcupine(self, pcm: bytes) -> bool:
        """Process audio with Porcupine"""
        try:
            # Convert bytes to int16 array
            pcm_int16 = struct.unpack_from("h" * self.frame_length, pcm)
            
            # Process frame
            keyword_index = self.detector.process(pcm_int16)
            
            return keyword_index >= 0
            
        except Exception as e:
            logger.error(f"Porcupine processing error: {e}")
            return False
    
    def _process_vosk(self, pcm: bytes) -> bool:
        """Process audio with Vosk"""
        try:
            import json
            
            # Accept audio data
            if self.detector.AcceptWaveform(pcm):
                result = json.loads(self.detector.Result())
                text = result.get("text", "").lower()
                
                # Check if wake word is in transcribed text
                if self.wake_word in text:
                    return True
            else:
                # Check partial results too
                partial = json.loads(self.detector.PartialResult())
                text = partial.get("partial", "").lower()
                
                if self.wake_word in text:
                    return True
            
            return False
            
        except Exception as e:
            logger.error(f"Vosk processing error: {e}")
            return False
    
    def _process_snowboy(self, pcm: bytes) -> bool:
        """Process audio with Snowboy"""
        try:
            # Snowboy expects audio data as string
            result = self.detector.RunDetection(pcm)
            
            # result > 0 means detection
            return result > 0
            
        except Exception as e:
            logger.error(f"Snowboy processing error: {e}")
            return False
    
    def __del__(self):
        """Cleanup on deletion"""
        self.stop_listening()
        
        if self.detector and self.backend == "porcupine":
            try:
                self.detector.delete()
            except:
                pass


# Example callback function
def on_wake_word_detected():
    """Called when wake word is detected"""
    print("🎙️  Wake word detected! JARVIS is listening...")


# Factory function for easy creation
def create_wake_word_detector(
    wake_word: str = "jarvis",
    sensitivity: float = 0.5,
    callback: Optional[Callable] = None,
    backend: str = "vosk"
) -> WakeWordDetector:
    """
    Create and configure a wake word detector.
    
    Args:
        wake_word: Wake word to detect (default: "jarvis")
        sensitivity: Detection sensitivity 0.0-1.0 (default: 0.5)
        callback: Function to call on detection
        backend: Backend to use ('porcupine', 'vosk', 'snowboy')
        
    Returns:
        WakeWordDetector: Configured detector instance
    """
    return WakeWordDetector(
        backend=backend,
        wake_word=wake_word,
        sensitivity=sensitivity,
        callback=callback or on_wake_word_detected
    )
