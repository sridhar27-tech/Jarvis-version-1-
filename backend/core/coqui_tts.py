"""
Coqui TTS Integration for JARVIS v2.0

Provides advanced text-to-speech with voice cloning capabilities using Coqui TTS.
Coqui TTS is an open-source, production-ready speech synthesis toolkit.

Features:
- Multiple pre-trained voices (22+ languages)
- Voice cloning from audio samples
- Multi-speaker models
- Real-time synthesis
- Voice conversion
- Emotion control
"""

import logging
import os
import tempfile
import wave
from pathlib import Path
from typing import Optional, List, Dict, Tuple
import numpy as np

logger = logging.getLogger(__name__)


class CoquiTTSEngine:
    """
    Coqui TTS engine for high-quality speech synthesis.
    """
    
    # Available models
    MODELS = {
        "english": {
            "fast": "tts_models/en/ljspeech/tacotron2-DDC",
            "quality": "tts_models/en/ljspeech/glow-tts",
            "neural": "tts_models/en/ljspeech/vits",
            "multi-speaker": "tts_models/en/vctk/vits"
        },
        "spanish": {
            "default": "tts_models/es/mai/tacotron2-DDC"
        },
        "french": {
            "default": "tts_models/fr/mai/tacotron2-DDC"
        },
        "german": {
            "default": "tts_models/de/thorsten/tacotron2-DDC"
        },
        "hindi": {
            "default": "tts_models/hi/mai/tacotron2-DDC"
        },
        "multilingual": {
            "default": "tts_models/multilingual/multi-dataset/your_tts"
        }
    }
    
    def __init__(
        self,
        language: str = "english",
        model_name: Optional[str] = None,
        use_gpu: bool = False
    ):
        """
        Initialize Coqui TTS engine.
        
        Args:
            language: Target language (english, spanish, french, german, hindi)
            model_name: Specific model name (optional, uses default if not specified)
            use_gpu: Use GPU acceleration if available
        """
        self.language = language
        self.model_name = model_name
        self.use_gpu = use_gpu
        
        self.tts = None
        self.speaker_manager = None
        self.current_speaker = None
        
        # Initialize TTS
        self._init_tts()
    
    def _init_tts(self):
        """Initialize Coqui TTS model"""
        try:
            from TTS.api import TTS
            
            # Determine model to use
            if self.model_name:
                model = self.model_name
            else:
                # Get default model for language
                if self.language in self.MODELS:
                    # Use first available model variant
                    models = self.MODELS[self.language]
                    model = list(models.values())[0]
                else:
                    logger.warning(f"Language '{self.language}' not found, using English")
                    model = self.MODELS["english"]["neural"]
            
            logger.info(f"Loading Coqui TTS model: {model}")
            
            # Initialize TTS (downloads model if needed)
            self.tts = TTS(
                model_name=model,
                gpu=self.use_gpu
            )
            
            # Check if multi-speaker model
            if hasattr(self.tts, 'speakers') and self.tts.speakers:
                self.speaker_manager = self.tts.speakers
                self.current_speaker = self.speaker_manager[0] if len(self.speaker_manager) > 0 else None
                logger.info(f"Multi-speaker model loaded with {len(self.speaker_manager)} speakers")
            
            logger.info("Coqui TTS initialized successfully")
            
        except ImportError:
            logger.error("TTS library not installed. Install with: pip install TTS")
            raise
        except Exception as e:
            logger.error(f"Failed to initialize Coqui TTS: {e}")
            raise
    
    def synthesize(
        self,
        text: str,
        output_path: Optional[str] = None,
        speaker: Optional[str] = None,
        speed: float = 1.0
    ) -> str:
        """
        Synthesize speech from text.
        
        Args:
            text: Text to synthesize
            output_path: Path to save audio file (default: temp file)
            speaker: Speaker name for multi-speaker models
            speed: Speech speed multiplier (0.5-2.0)
            
        Returns:
            Path to generated audio file
        """
        if not self.tts:
            raise RuntimeError("TTS engine not initialized")
        
        try:
            # Create output path if not specified
            if not output_path:
                temp_fd, output_path = tempfile.mkstemp(suffix='.wav')
                os.close(temp_fd)
            
            # Set speaker if specified and available
            if speaker and self.speaker_manager and speaker in self.speaker_manager:
                logger.info(f"Using speaker: {speaker}")
            elif self.speaker_manager and self.current_speaker:
                speaker = self.current_speaker
            else:
                speaker = None
            
            # Synthesize
            if speaker:
                self.tts.tts_to_file(
                    text=text,
                    file_path=output_path,
                    speaker=speaker
                )
            else:
                self.tts.tts_to_file(
                    text=text,
                    file_path=output_path
                )
            
            # Adjust speed if needed (using audio processing)
            if speed != 1.0:
                output_path = self._adjust_speed(output_path, speed)
            
            logger.info(f"Synthesized speech saved to: {output_path}")
            return output_path
            
        except Exception as e:
            logger.error(f"Synthesis error: {e}")
            raise
    
    def synthesize_to_bytes(
        self,
        text: str,
        speaker: Optional[str] = None,
        speed: float = 1.0
    ) -> bytes:
        """
        Synthesize speech and return as bytes.
        
        Args:
            text: Text to synthesize
            speaker: Speaker name for multi-speaker models
            speed: Speech speed multiplier
            
        Returns:
            Audio data as bytes (WAV format)
        """
        # Generate to temp file
        temp_path = self.synthesize(text, speaker=speaker, speed=speed)
        
        try:
            # Read file
            with open(temp_path, 'rb') as f:
                audio_bytes = f.read()
            
            return audio_bytes
            
        finally:
            # Clean up temp file
            if os.path.exists(temp_path):
                os.unlink(temp_path)
    
    def clone_voice(
        self,
        text: str,
        reference_audio: str,
        output_path: Optional[str] = None
    ) -> str:
        """
        Clone a voice from reference audio and synthesize text.
        
        Args:
            text: Text to synthesize
            reference_audio: Path to reference audio file (3-10 seconds)
            output_path: Path to save output (optional)
            
        Returns:
            Path to generated audio with cloned voice
        """
        if not self.tts:
            raise RuntimeError("TTS engine not initialized")
        
        try:
            # Create output path if not specified
            if not output_path:
                temp_fd, output_path = tempfile.mkstemp(suffix='.wav')
                os.close(temp_fd)
            
            # Check if model supports voice cloning
            if not hasattr(self.tts, 'tts_with_vc'):
                logger.warning("Current model does not support voice cloning")
                # Fall back to regular synthesis
                return self.synthesize(text, output_path)
            
            # Perform voice cloning
            logger.info(f"Cloning voice from: {reference_audio}")
            
            self.tts.tts_with_vc_to_file(
                text=text,
                file_path=output_path,
                speaker_wav=reference_audio
            )
            
            logger.info(f"Voice cloned speech saved to: {output_path}")
            return output_path
            
        except Exception as e:
            logger.error(f"Voice cloning error: {e}")
            raise
    
    def convert_voice(
        self,
        source_audio: str,
        target_speaker: str,
        output_path: Optional[str] = None
    ) -> str:
        """
        Convert voice in existing audio to different speaker.
        
        Args:
            source_audio: Path to source audio
            target_speaker: Target speaker name
            output_path: Output path (optional)
            
        Returns:
            Path to converted audio
        """
        if not self.tts:
            raise RuntimeError("TTS engine not initialized")
        
        if not self.speaker_manager:
            raise RuntimeError("Voice conversion requires multi-speaker model")
        
        try:
            # Create output path
            if not output_path:
                temp_fd, output_path = tempfile.mkstemp(suffix='.wav')
                os.close(temp_fd)
            
            logger.info(f"Converting voice to: {target_speaker}")
            
            # Perform voice conversion
            self.tts.voice_conversion_to_file(
                source_wav=source_audio,
                target_wav=output_path,
                speaker=target_speaker
            )
            
            logger.info(f"Voice converted audio saved to: {output_path}")
            return output_path
            
        except Exception as e:
            logger.error(f"Voice conversion error: {e}")
            raise
    
    def list_speakers(self) -> List[str]:
        """
        List available speakers for multi-speaker models.
        
        Returns:
            List of speaker names
        """
        if not self.speaker_manager:
            return []
        
        return list(self.speaker_manager)
    
    def set_speaker(self, speaker_name: str) -> bool:
        """
        Set active speaker for synthesis.
        
        Args:
            speaker_name: Speaker name from list_speakers()
            
        Returns:
            True if speaker set successfully
        """
        if not self.speaker_manager:
            logger.warning("Current model is not multi-speaker")
            return False
        
        if speaker_name not in self.speaker_manager:
            logger.error(f"Speaker '{speaker_name}' not found")
            return False
        
        self.current_speaker = speaker_name
        logger.info(f"Active speaker set to: {speaker_name}")
        return True
    
    def _adjust_speed(self, audio_path: str, speed: float) -> str:
        """
        Adjust audio playback speed.
        
        Args:
            audio_path: Path to audio file
            speed: Speed multiplier (0.5-2.0)
            
        Returns:
            Path to adjusted audio file
        """
        try:
            import soundfile as sf
            from scipy import signal
            
            # Read audio
            data, sample_rate = sf.read(audio_path)
            
            # Resample for speed adjustment
            new_length = int(len(data) / speed)
            adjusted = signal.resample(data, new_length)
            
            # Save adjusted audio
            output_path = audio_path.replace('.wav', f'_speed{speed}.wav')
            sf.write(output_path, adjusted, sample_rate)
            
            # Remove original
            os.unlink(audio_path)
            
            return output_path
            
        except ImportError:
            logger.warning("soundfile or scipy not installed, speed adjustment skipped")
            return audio_path
        except Exception as e:
            logger.error(f"Speed adjustment failed: {e}")
            return audio_path
    
    def is_available(self) -> bool:
        """Check if TTS engine is ready"""
        return self.tts is not None
    
    def get_info(self) -> Dict:
        """Get TTS engine information"""
        return {
            "language": self.language,
            "model": self.model_name or "default",
            "gpu_enabled": self.use_gpu,
            "multi_speaker": self.speaker_manager is not None,
            "num_speakers": len(self.speaker_manager) if self.speaker_manager else 0,
            "current_speaker": self.current_speaker,
            "available": self.is_available()
        }


def create_coqui_tts(
    language: str = "english",
    model: Optional[str] = None,
    use_gpu: bool = False
) -> Optional[CoquiTTSEngine]:
    """
    Factory function to create Coqui TTS engine.
    
    Args:
        language: Target language
        model: Specific model name (optional)
        use_gpu: Use GPU acceleration
        
    Returns:
        CoquiTTSEngine instance, or None if initialization fails
    """
    try:
        engine = CoquiTTSEngine(
            language=language,
            model_name=model,
            use_gpu=use_gpu
        )
        
        if engine.is_available():
            return engine
        else:
            logger.error("Coqui TTS initialization failed")
            return None
            
    except Exception as e:
        logger.error(f"Could not create Coqui TTS engine: {e}")
        return None


def list_available_models() -> Dict[str, List[str]]:
    """
    List all available Coqui TTS models.
    
    Returns:
        Dictionary of languages and their models
    """
    try:
        from TTS.api import TTS
        
        # Get list of models
        models = TTS.list_models()
        
        # Organize by language
        organized = {}
        for model in models:
            parts = model.split('/')
            if len(parts) >= 2:
                lang = parts[1]
                if lang not in organized:
                    organized[lang] = []
                organized[lang].append(model)
        
        return organized
        
    except Exception as e:
        logger.error(f"Failed to list models: {e}")
        return CoquiTTSEngine.MODELS


# Test function
def test_coqui_tts():
    """Test Coqui TTS functionality"""
    print("Testing Coqui TTS...")
    
    # Create engine
    engine = create_coqui_tts(language="english", use_gpu=False)
    
    if not engine:
        print("❌ Failed to create Coqui TTS engine")
        return
    
    print("✅ Coqui TTS engine created successfully")
    print(f"   Info: {engine.get_info()}")
    
    # List speakers if multi-speaker
    speakers = engine.list_speakers()
    if speakers:
        print(f"\n📢 Available speakers ({len(speakers)}):")
        for speaker in speakers[:5]:  # Show first 5
            print(f"   - {speaker}")
    
    # Test synthesis
    print("\n🎙️  Testing synthesis...")
    try:
        output = engine.synthesize("Hello, I am JARVIS, your AI assistant.")
        print(f"✅ Audio generated: {output}")
        
        # Clean up
        if os.path.exists(output):
            os.unlink(output)
            
    except Exception as e:
        print(f"❌ Synthesis failed: {e}")
    
    print("\n✨ Coqui TTS test complete!")


if __name__ == "__main__":
    # Run test
    test_coqui_tts()
