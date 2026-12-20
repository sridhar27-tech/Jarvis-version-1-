"""
Vosk Integration as Fallback for JARVIS v2.0

Provides robust open-source speech recognition fallback using Vosk.
Handles model management, automatic downloading, and optimized detection.

Features:
- Automatic model download if missing
- Multiple language support
- Optimized for wake word detection
- Low latency streaming recognition
- Offline capability (no internet required after model download)
"""

import logging
import os
import json
import zipfile
import requests
from pathlib import Path
from typing import Optional, Dict, List, Tuple
from urllib.request import urlopen
import shutil

logger = logging.getLogger(__name__)


class VoskModelManager:
    """
    Manages Vosk model downloading and caching.
    """
    
    # Available Vosk models by language
    MODELS = {
        "en": {
            "small": {
                "name": "vosk-model-small-en-us-0.15",
                "url": "https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip",
                "size_mb": 40
            },
            "medium": {
                "name": "vosk-model-en-us-0.22",
                "url": "https://alphacephei.com/vosk/models/vosk-model-en-us-0.22.zip",
                "size_mb": 1800
            }
        },
        "es": {
            "small": {
                "name": "vosk-model-small-es-0.42",
                "url": "https://alphacephei.com/vosk/models/vosk-model-small-es-0.42.zip",
                "size_mb": 39
            }
        },
        "fr": {
            "small": {
                "name": "vosk-model-small-fr-0.22",
                "url": "https://alphacephei.com/vosk/models/vosk-model-small-fr-0.22.zip",
                "size_mb": 41
            }
        },
        "de": {
            "small": {
                "name": "vosk-model-small-de-0.15",
                "url": "https://alphacephei.com/vosk/models/vosk-model-small-de-0.15.zip",
                "size_mb": 45
            }
        },
        "hi": {
            "small": {
                "name": "vosk-model-small-hi-0.22",
                "url": "https://alphacephei.com/vosk/models/vosk-model-small-hi-0.22.zip",
                "size_mb": 42
            }
        }
    }
    
    def __init__(self, models_dir: Optional[Path] = None):
        """
        Initialize model manager.
        
        Args:
            models_dir: Directory to store models (default: backend/models)
        """
        if models_dir is None:
            models_dir = Path(__file__).parent.parent / "models"
        
        self.models_dir = Path(models_dir)
        self.models_dir.mkdir(parents=True, exist_ok=True)
        
        logger.info(f"Vosk models directory: {self.models_dir}")
    
    def get_model_path(self, language: str = "en", size: str = "small") -> Optional[Path]:
        """
        Get path to model, downloading if necessary.
        
        Args:
            language: Language code (en, es, fr, de, hi)
            size: Model size (small, medium)
            
        Returns:
            Path to model directory, or None if unavailable
        """
        # Check if language/size exists
        if language not in self.MODELS:
            logger.error(f"Language '{language}' not supported")
            return None
        
        if size not in self.MODELS[language]:
            logger.warning(f"Size '{size}' not available for '{language}', using 'small'")
            size = "small"
        
        model_info = self.MODELS[language][size]
        model_path = self.models_dir / model_info["name"]
        
        # Check if model exists
        if model_path.exists() and (model_path / "am").exists():
            logger.info(f"Model found: {model_path}")
            return model_path
        
        # Download model
        logger.info(f"Model not found, downloading ({model_info['size_mb']}MB)...")
        
        try:
            self._download_model(model_info["url"], model_path)
            logger.info(f"Model downloaded successfully: {model_path}")
            return model_path
            
        except Exception as e:
            logger.error(f"Failed to download model: {e}")
            return None
    
    def _download_model(self, url: str, dest_path: Path):
        """
        Download and extract Vosk model.
        
        Args:
            url: URL to model zip file
            dest_path: Destination directory
        """
        zip_path = dest_path.parent / f"{dest_path.name}.zip"
        
        try:
            # Download with progress
            logger.info(f"Downloading from {url}...")
            
            response = requests.get(url, stream=True)
            response.raise_for_status()
            
            total_size = int(response.headers.get('content-length', 0))
            downloaded = 0
            
            with open(zip_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
                        downloaded += len(chunk)
                        
                        # Log progress every 10MB
                        if downloaded % (10 * 1024 * 1024) == 0:
                            progress = (downloaded / total_size * 100) if total_size > 0 else 0
                            logger.info(f"Download progress: {progress:.1f}%")
            
            logger.info("Download complete, extracting...")
            
            # Extract zip
            with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                zip_ref.extractall(dest_path.parent)
            
            logger.info("Extraction complete")
            
        finally:
            # Clean up zip file
            if zip_path.exists():
                zip_path.unlink()


class VoskFallbackRecognizer:
    """
    Vosk-based speech recognizer with fallback capabilities.
    Optimized for wake word detection and general transcription.
    """
    
    def __init__(
        self,
        language: str = "en",
        model_size: str = "small",
        sample_rate: int = 16000
    ):
        """
        Initialize Vosk recognizer.
        
        Args:
            language: Language code (en, es, fr, de, hi)
            model_size: Model size (small, medium)
            sample_rate: Audio sample rate in Hz
        """
        self.language = language
        self.model_size = model_size
        self.sample_rate = sample_rate
        
        self.model = None
        self.recognizer = None
        
        # Initialize
        self._init_vosk()
    
    def _init_vosk(self):
        """Initialize Vosk model and recognizer"""
        try:
            from vosk import Model, KaldiRecognizer
            
            # Get model path (download if needed)
            model_manager = VoskModelManager()
            model_path = model_manager.get_model_path(self.language, self.model_size)
            
            if not model_path:
                raise RuntimeError(f"Failed to get Vosk model for {self.language}")
            
            # Load model
            logger.info(f"Loading Vosk model from {model_path}...")
            self.model = Model(str(model_path))
            
            # Create recognizer
            self.recognizer = KaldiRecognizer(self.model, self.sample_rate)
            
            # Configure for optimal performance
            self.recognizer.SetMaxAlternatives(0)
            self.recognizer.SetWords(True)
            
            logger.info("Vosk fallback initialized successfully")
            
        except ImportError:
            logger.error("vosk not installed. Install with: pip install vosk")
            raise
        except Exception as e:
            logger.error(f"Failed to initialize Vosk: {e}")
            raise
    
    def recognize_audio(self, audio_data: bytes) -> Optional[str]:
        """
        Recognize speech from audio data.
        
        Args:
            audio_data: Raw audio bytes (16-bit PCM)
            
        Returns:
            Recognized text, or None if no speech detected
        """
        if not self.recognizer:
            logger.error("Vosk recognizer not initialized")
            return None
        
        try:
            # Process audio
            if self.recognizer.AcceptWaveform(audio_data):
                result = json.loads(self.recognizer.Result())
                text = result.get("text", "").strip()
                
                if text:
                    logger.debug(f"Vosk recognized: {text}")
                    return text
            
            return None
            
        except Exception as e:
            logger.error(f"Recognition error: {e}")
            return None
    
    def get_partial_result(self) -> str:
        """
        Get partial recognition result (for real-time feedback).
        
        Returns:
            Partial text recognized so far
        """
        if not self.recognizer:
            return ""
        
        try:
            partial = json.loads(self.recognizer.PartialResult())
            return partial.get("partial", "")
        except:
            return ""
    
    def reset(self):
        """Reset recognizer state"""
        if self.recognizer:
            try:
                # Reset by creating new recognizer
                from vosk import KaldiRecognizer
                self.recognizer = KaldiRecognizer(self.model, self.sample_rate)
                self.recognizer.SetMaxAlternatives(0)
                self.recognizer.SetWords(True)
            except Exception as e:
                logger.error(f"Failed to reset recognizer: {e}")
    
    def detect_wake_word(self, audio_data: bytes, wake_word: str) -> bool:
        """
        Detect wake word in audio stream.
        Optimized for low-latency detection.
        
        Args:
            audio_data: Raw audio bytes
            wake_word: Wake word to detect (lowercase)
            
        Returns:
            True if wake word detected, False otherwise
        """
        if not self.recognizer:
            return False
        
        try:
            # Check both final and partial results
            if self.recognizer.AcceptWaveform(audio_data):
                result = json.loads(self.recognizer.Result())
                text = result.get("text", "").lower()
                
                if wake_word in text:
                    logger.info(f"Wake word '{wake_word}' detected in final result")
                    return True
            else:
                # Check partial for faster detection
                partial = json.loads(self.recognizer.PartialResult())
                text = partial.get("partial", "").lower()
                
                if wake_word in text:
                    logger.info(f"Wake word '{wake_word}' detected in partial result")
                    return True
            
            return False
            
        except Exception as e:
            logger.error(f"Wake word detection error: {e}")
            return False
    
    def transcribe_file(self, audio_file_path: str) -> List[Dict[str, any]]:
        """
        Transcribe audio file with word timestamps.
        
        Args:
            audio_file_path: Path to WAV file (16kHz, mono)
            
        Returns:
            List of recognition results with timestamps
        """
        import wave
        
        try:
            wf = wave.open(audio_file_path, "rb")
            
            # Verify format
            if wf.getnchannels() != 1 or wf.getsampwidth() != 2 or \
               wf.getframerate() != self.sample_rate:
                logger.error(f"Audio file must be WAV mono PCM 16-bit {self.sample_rate}Hz")
                return []
            
            results = []
            
            # Process in chunks
            while True:
                data = wf.readframes(4000)
                if len(data) == 0:
                    break
                
                if self.recognizer.AcceptWaveform(data):
                    result = json.loads(self.recognizer.Result())
                    if result.get("text"):
                        results.append(result)
            
            # Get final result
            final = json.loads(self.recognizer.FinalResult())
            if final.get("text"):
                results.append(final)
            
            wf.close()
            
            return results
            
        except Exception as e:
            logger.error(f"File transcription error: {e}")
            return []
    
    def is_available(self) -> bool:
        """Check if Vosk is properly initialized"""
        return self.model is not None and self.recognizer is not None


def create_vosk_fallback(
    language: str = "en",
    model_size: str = "small",
    sample_rate: int = 16000
) -> Optional[VoskFallbackRecognizer]:
    """
    Factory function to create Vosk fallback recognizer.
    
    Args:
        language: Language code (en, es, fr, de, hi)
        model_size: Model size (small, medium)
        sample_rate: Audio sample rate in Hz
        
    Returns:
        VoskFallbackRecognizer instance, or None if initialization fails
    """
    try:
        recognizer = VoskFallbackRecognizer(
            language=language,
            model_size=model_size,
            sample_rate=sample_rate
        )
        
        if recognizer.is_available():
            return recognizer
        else:
            logger.error("Vosk fallback initialization failed")
            return None
            
    except Exception as e:
        logger.error(f"Could not create Vosk fallback: {e}")
        return None


# Test function
def test_vosk_fallback():
    """Test Vosk fallback functionality"""
    print("Testing Vosk Fallback...")
    
    # Create recognizer
    recognizer = create_vosk_fallback(language="en", model_size="small")
    
    if not recognizer:
        print("❌ Failed to create Vosk recognizer")
        return
    
    print("✅ Vosk recognizer created successfully")
    print(f"   Language: {recognizer.language}")
    print(f"   Model size: {recognizer.model_size}")
    print(f"   Sample rate: {recognizer.sample_rate}Hz")
    
    # Test wake word detection (would need actual audio)
    print("\n📝 Wake word detection ready")
    print("   Supported: 'jarvis', 'computer', 'hey assistant', etc.")
    
    print("\n✨ Vosk fallback is operational!")


if __name__ == "__main__":
    # Run test
    test_vosk_fallback()
