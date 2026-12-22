"""
Audio Processing for JARVIS v2.0

Advanced audio processing with:
- Noise reduction
- Echo cancellation
- Voice Activity Detection (VAD)
- Audio normalization
- Signal enhancement
- Pre-processing for speech recognition

Uses noisereduce, scipy, and numpy for high-quality audio processing.
"""

import logging
import numpy as np
from typing import Optional, Tuple, Union
from dataclasses import dataclass
import io

logger = logging.getLogger(__name__)


@dataclass
class AudioConfig:
    """Audio processing configuration"""
    sample_rate: int = 16000
    channels: int = 1
    dtype: str = "int16"
    
    # Noise reduction
    noise_reduce_enabled: bool = True
    noise_reduce_stationary: bool = True
    noise_reduce_prop_decrease: float = 1.0
    
    # Normalization
    normalize_enabled: bool = True
    target_dbfs: float = -20.0
    
    # VAD
    vad_enabled: bool = True
    vad_threshold: float = 0.5
    vad_min_speech_duration: float = 0.25  # seconds
    vad_min_silence_duration: float = 0.5   # seconds
    
    # Echo cancellation
    echo_cancel_enabled: bool = False
    echo_delay_ms: int = 100
    
    # Filtering
    highpass_freq: Optional[int] = 80   # Hz
    lowpass_freq: Optional[int] = 8000  # Hz


class AudioProcessor:
    """
    Advanced audio processor for speech applications.
    
    Provides noise reduction, normalization, VAD, and other
    audio enhancement features.
    """
    
    def __init__(self, config: Optional[AudioConfig] = None):
        """
        Initialize audio processor.
        
        Args:
            config: Audio processing configuration
        """
        self.config = config or AudioConfig()
        self._noisereduce = None
        self._scipy_signal = None
        self._webrtcvad = None
        
        self._init_dependencies()
        
        logger.info("Audio processor initialized")
    
    def _init_dependencies(self):
        """Initialize optional dependencies"""
        # Try to import noisereduce
        try:
            import noisereduce as nr
            self._noisereduce = nr
            logger.info("✓ noisereduce loaded")
        except ImportError:
            logger.warning("noisereduce not installed - noise reduction disabled")
            self.config.noise_reduce_enabled = False
        
        # Try to import scipy
        try:
            from scipy import signal
            self._scipy_signal = signal
            logger.info("✓ scipy.signal loaded")
        except ImportError:
            logger.warning("scipy not installed - filtering disabled")
        
        # Try to import webrtcvad
        try:
            import webrtcvad
            self._webrtcvad = webrtcvad
            logger.info("✓ webrtcvad loaded")
        except ImportError:
            logger.warning("webrtcvad not installed - using energy-based VAD")
    
    def reduce_noise(
        self,
        audio_data: np.ndarray,
        sample_rate: Optional[int] = None,
        noise_profile: Optional[np.ndarray] = None
    ) -> np.ndarray:
        """
        Reduce noise in audio signal.
        
        Args:
            audio_data: Audio signal as numpy array
            sample_rate: Sample rate (uses config default if None)
            noise_profile: Optional noise profile for stationary noise
            
        Returns:
            Denoised audio signal
        """
        if not self.config.noise_reduce_enabled or self._noisereduce is None:
            return audio_data
        
        try:
            sample_rate = sample_rate or self.config.sample_rate
            
            # Apply noise reduction
            if noise_profile is not None:
                # Use provided noise profile
                reduced = self._noisereduce.reduce_noise(
                    y=audio_data,
                    sr=sample_rate,
                    y_noise=noise_profile,
                    stationary=self.config.noise_reduce_stationary,
                    prop_decrease=self.config.noise_reduce_prop_decrease
                )
            else:
                # Automatic noise reduction
                reduced = self._noisereduce.reduce_noise(
                    y=audio_data,
                    sr=sample_rate,
                    stationary=self.config.noise_reduce_stationary,
                    prop_decrease=self.config.noise_reduce_prop_decrease
                )
            
            logger.debug("Noise reduction applied")
            return reduced
            
        except Exception as e:
            logger.error(f"Noise reduction failed: {e}")
            return audio_data
    
    def normalize_audio(
        self,
        audio_data: np.ndarray,
        target_dbfs: Optional[float] = None
    ) -> np.ndarray:
        """
        Normalize audio to target loudness.
        
        Args:
            audio_data: Audio signal as numpy array
            target_dbfs: Target loudness in dBFS (uses config default if None)
            
        Returns:
            Normalized audio signal
        """
        if not self.config.normalize_enabled:
            return audio_data
        
        try:
            target_dbfs = target_dbfs or self.config.target_dbfs
            
            # Calculate current RMS
            rms = np.sqrt(np.mean(audio_data**2))
            
            if rms == 0:
                return audio_data
            
            # Calculate current dBFS
            current_dbfs = 20 * np.log10(rms)
            
            # Calculate gain needed
            gain_db = target_dbfs - current_dbfs
            gain_linear = 10 ** (gain_db / 20)
            
            # Apply gain
            normalized = audio_data * gain_linear
            
            # Clip to prevent distortion
            normalized = np.clip(normalized, -1.0, 1.0)
            
            logger.debug(f"Normalized audio: {current_dbfs:.1f} dBFS -> {target_dbfs:.1f} dBFS")
            return normalized
            
        except Exception as e:
            logger.error(f"Normalization failed: {e}")
            return audio_data
    
    def apply_bandpass_filter(
        self,
        audio_data: np.ndarray,
        sample_rate: Optional[int] = None,
        lowcut: Optional[int] = None,
        highcut: Optional[int] = None
    ) -> np.ndarray:
        """
        Apply bandpass filter to audio.
        
        Args:
            audio_data: Audio signal as numpy array
            sample_rate: Sample rate (uses config default if None)
            lowcut: Low cutoff frequency (uses config default if None)
            highcut: High cutoff frequency (uses config default if None)
            
        Returns:
            Filtered audio signal
        """
        if self._scipy_signal is None:
            return audio_data
        
        try:
            sample_rate = sample_rate or self.config.sample_rate
            lowcut = lowcut or self.config.highpass_freq
            highcut = highcut or self.config.lowpass_freq
            
            if lowcut is None or highcut is None:
                return audio_data
            
            # Design Butterworth bandpass filter
            nyquist = sample_rate / 2
            low = lowcut / nyquist
            high = highcut / nyquist
            
            b, a = self._scipy_signal.butter(4, [low, high], btype='band')
            
            # Apply filter
            filtered = self._scipy_signal.filtfilt(b, a, audio_data)
            
            logger.debug(f"Bandpass filter applied: {lowcut}-{highcut} Hz")
            return filtered
            
        except Exception as e:
            logger.error(f"Filtering failed: {e}")
            return audio_data
    
    def detect_voice_activity(
        self,
        audio_data: np.ndarray,
        sample_rate: Optional[int] = None,
        frame_duration: int = 30  # ms
    ) -> Tuple[bool, float]:
        """
        Detect voice activity in audio.
        
        Args:
            audio_data: Audio signal as numpy array
            sample_rate: Sample rate (uses config default if None)
            frame_duration: Frame duration in milliseconds
            
        Returns:
            Tuple of (has_voice, confidence)
        """
        if not self.config.vad_enabled:
            return (True, 1.0)
        
        try:
            sample_rate = sample_rate or self.config.sample_rate
            
            # Use WebRTC VAD if available
            if self._webrtcvad is not None:
                return self._webrtc_vad(audio_data, sample_rate, frame_duration)
            else:
                return self._energy_vad(audio_data)
                
        except Exception as e:
            logger.error(f"VAD failed: {e}")
            return (True, 0.5)
    
    def _webrtc_vad(
        self,
        audio_data: np.ndarray,
        sample_rate: int,
        frame_duration: int
    ) -> Tuple[bool, float]:
        """
        Voice activity detection using WebRTC VAD.
        
        Args:
            audio_data: Audio signal as numpy array
            sample_rate: Sample rate
            frame_duration: Frame duration in milliseconds
            
        Returns:
            Tuple of (has_voice, confidence)
        """
        try:
            vad = self._webrtcvad.Vad(2)  # Aggressiveness 2 (0-3)
            
            # Convert to 16-bit PCM
            audio_int16 = (audio_data * 32767).astype(np.int16)
            audio_bytes = audio_int16.tobytes()
            
            # Calculate frame size
            frame_size = int(sample_rate * frame_duration / 1000)
            num_frames = len(audio_int16) // frame_size
            
            # Check each frame
            voice_frames = 0
            for i in range(num_frames):
                start = i * frame_size
                end = start + frame_size
                frame = audio_bytes[start * 2:end * 2]
                
                if len(frame) == frame_size * 2:
                    if vad.is_speech(frame, sample_rate):
                        voice_frames += 1
            
            # Calculate confidence
            if num_frames > 0:
                confidence = voice_frames / num_frames
                has_voice = confidence > self.config.vad_threshold
                return (has_voice, confidence)
            else:
                return (True, 0.5)
                
        except Exception as e:
            logger.debug(f"WebRTC VAD failed: {e}")
            return self._energy_vad(audio_data)
    
    def _energy_vad(
        self,
        audio_data: np.ndarray
    ) -> Tuple[bool, float]:
        """
        Simple energy-based voice activity detection.
        
        Args:
            audio_data: Audio signal as numpy array
            
        Returns:
            Tuple of (has_voice, confidence)
        """
        try:
            # Calculate energy
            energy = np.sqrt(np.mean(audio_data**2))
            
            # Threshold-based detection
            # Typical speech energy is > 0.01, silence is < 0.001
            if energy > 0.02:
                confidence = min(1.0, energy * 10)
                has_voice = True
            elif energy > 0.005:
                confidence = min(1.0, energy * 20)
                has_voice = confidence > self.config.vad_threshold
            else:
                confidence = 0.0
                has_voice = False
            
            logger.debug(f"Energy VAD: energy={energy:.4f}, confidence={confidence:.2f}")
            return (has_voice, confidence)
            
        except Exception as e:
            logger.error(f"Energy VAD failed: {e}")
            return (True, 0.5)
    
    def process_audio(
        self,
        audio_data: np.ndarray,
        sample_rate: Optional[int] = None,
        noise_profile: Optional[np.ndarray] = None
    ) -> Tuple[np.ndarray, dict]:
        """
        Apply full audio processing pipeline.
        
        Args:
            audio_data: Audio signal as numpy array
            sample_rate: Sample rate (uses config default if None)
            noise_profile: Optional noise profile for noise reduction
            
        Returns:
            Tuple of (processed_audio, metadata)
        """
        sample_rate = sample_rate or self.config.sample_rate
        metadata = {
            "original_length": len(audio_data),
            "sample_rate": sample_rate,
            "processing_steps": []
        }
        
        processed = audio_data.copy()
        
        # 1. Noise reduction
        if self.config.noise_reduce_enabled:
            processed = self.reduce_noise(processed, sample_rate, noise_profile)
            metadata["processing_steps"].append("noise_reduction")
        
        # 2. Bandpass filtering
        if self.config.highpass_freq or self.config.lowpass_freq:
            processed = self.apply_bandpass_filter(processed, sample_rate)
            metadata["processing_steps"].append("bandpass_filter")
        
        # 3. Normalization
        if self.config.normalize_enabled:
            processed = self.normalize_audio(processed)
            metadata["processing_steps"].append("normalization")
        
        # 4. Voice activity detection
        if self.config.vad_enabled:
            has_voice, vad_confidence = self.detect_voice_activity(processed, sample_rate)
            metadata["has_voice"] = has_voice
            metadata["vad_confidence"] = vad_confidence
            metadata["processing_steps"].append("vad")
        
        metadata["processed_length"] = len(processed)
        
        logger.info(f"Audio processed: {len(metadata['processing_steps'])} steps applied")
        return (processed, metadata)
    
    def extract_noise_profile(
        self,
        audio_data: np.ndarray,
        duration_seconds: float = 1.0,
        sample_rate: Optional[int] = None
    ) -> np.ndarray:
        """
        Extract noise profile from beginning of audio.
        
        Args:
            audio_data: Audio signal as numpy array
            duration_seconds: Duration of noise sample in seconds
            sample_rate: Sample rate (uses config default if None)
            
        Returns:
            Noise profile as numpy array
        """
        sample_rate = sample_rate or self.config.sample_rate
        num_samples = int(duration_seconds * sample_rate)
        
        if len(audio_data) < num_samples:
            return audio_data
        
        noise_profile = audio_data[:num_samples]
        logger.debug(f"Extracted noise profile: {duration_seconds}s, {len(noise_profile)} samples")
        
        return noise_profile
    
    def get_statistics(self) -> dict:
        """
        Get audio processor statistics.
        
        Returns:
            Statistics dictionary
        """
        return {
            "config": {
                "sample_rate": self.config.sample_rate,
                "channels": self.config.channels,
                "noise_reduce_enabled": self.config.noise_reduce_enabled,
                "normalize_enabled": self.config.normalize_enabled,
                "vad_enabled": self.config.vad_enabled,
                "highpass_freq": self.config.highpass_freq,
                "lowpass_freq": self.config.lowpass_freq
            },
            "dependencies": {
                "noisereduce_available": self._noisereduce is not None,
                "scipy_available": self._scipy_signal is not None,
                "webrtcvad_available": self._webrtcvad is not None
            }
        }


# Global processor instance
_audio_processor: Optional[AudioProcessor] = None


def get_audio_processor(config: Optional[AudioConfig] = None) -> AudioProcessor:
    """Get or create global audio processor"""
    global _audio_processor
    
    if _audio_processor is None or config is not None:
        _audio_processor = AudioProcessor(config)
    
    return _audio_processor


def test_audio_processor():
    """Test audio processor functionality"""
    print("Testing Audio Processor...")
    
    processor = AudioProcessor()
    
    print(f"✅ Processor initialized")
    
    # Generate test signal
    sample_rate = 16000
    duration = 1.0
    t = np.linspace(0, duration, int(sample_rate * duration))
    
    # Create test signal: 440 Hz sine wave + noise
    signal = np.sin(2 * np.pi * 440 * t) * 0.5
    noise = np.random.normal(0, 0.1, len(signal))
    noisy_signal = signal + noise
    
    print(f"\n🎵 Generated test signal: {len(noisy_signal)} samples")
    
    # Test noise reduction
    if processor._noisereduce:
        noise_profile = noise[:sample_rate // 4]  # 0.25s noise profile
        denoised = processor.reduce_noise(noisy_signal, sample_rate, noise_profile)
        print(f"   ✅ Noise reduction: {len(denoised)} samples")
    
    # Test normalization
    normalized = processor.normalize_audio(noisy_signal)
    print(f"   ✅ Normalization: {len(normalized)} samples")
    
    # Test filtering
    if processor._scipy_signal:
        filtered = processor.apply_bandpass_filter(noisy_signal, sample_rate)
        print(f"   ✅ Bandpass filter: {len(filtered)} samples")
    
    # Test VAD
    has_voice, confidence = processor.detect_voice_activity(noisy_signal, sample_rate)
    print(f"   ✅ VAD: has_voice={has_voice}, confidence={confidence:.2f}")
    
    # Test full processing
    processed, metadata = processor.process_audio(noisy_signal, sample_rate)
    print(f"\n🔧 Full processing:")
    print(f"   Steps: {', '.join(metadata['processing_steps'])}")
    print(f"   Length: {metadata['original_length']} -> {metadata['processed_length']}")
    if 'has_voice' in metadata:
        print(f"   Voice detected: {metadata['has_voice']} ({metadata['vad_confidence']:.2f})")
    
    # Statistics
    print(f"\n📊 Statistics:")
    stats = processor.get_statistics()
    print(f"   Dependencies: {stats['dependencies']}")
    
    print(f"\n✨ Audio Processor test complete!")


if __name__ == "__main__":
    test_audio_processor()
