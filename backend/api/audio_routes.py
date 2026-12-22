"""
Audio Processing API Routes for JARVIS v2.0

Endpoints for audio enhancement, noise reduction, and voice activity detection.
"""

from fastapi import APIRouter, HTTPException, UploadFile, File, Depends
from pydantic import BaseModel
from typing import Optional, List
from sqlalchemy.orm import Session
import logging
import numpy as np
import base64
import io

from ..core.audio_processor import get_audio_processor, AudioConfig, AudioProcessor
from database import get_db
from auth import get_current_user

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/audio", tags=["audio"])


# Request/Response Models
class AudioConfigRequest(BaseModel):
    """Audio configuration request"""
    sample_rate: Optional[int] = 16000
    channels: Optional[int] = 1
    noise_reduce_enabled: Optional[bool] = True
    normalize_enabled: Optional[bool] = True
    vad_enabled: Optional[bool] = True
    highpass_freq: Optional[int] = 80
    lowpass_freq: Optional[int] = 8000
    target_dbfs: Optional[float] = -20.0


class ProcessAudioRequest(BaseModel):
    """Request to process audio"""
    audio_base64: str
    sample_rate: int = 16000
    config: Optional[AudioConfigRequest] = None


class ProcessAudioResponse(BaseModel):
    """Audio processing response"""
    processed_audio_base64: str
    metadata: dict
    success: bool


class VADRequest(BaseModel):
    """Voice activity detection request"""
    audio_base64: str
    sample_rate: int = 16000
    frame_duration: int = 30


class VADResponse(BaseModel):
    """VAD response"""
    has_voice: bool
    confidence: float
    energy: Optional[float] = None


class NoiseProfileRequest(BaseModel):
    """Noise profile extraction request"""
    audio_base64: str
    sample_rate: int = 16000
    duration_seconds: float = 1.0


class NoiseProfileResponse(BaseModel):
    """Noise profile response"""
    noise_profile_base64: str
    duration_seconds: float
    num_samples: int


class AudioStatsResponse(BaseModel):
    """Audio processor statistics"""
    config: dict
    dependencies: dict


# Helper functions
def base64_to_audio(audio_base64: str) -> np.ndarray:
    """Convert base64 string to numpy audio array"""
    try:
        audio_bytes = base64.b64decode(audio_base64)
        audio_array = np.frombuffer(audio_bytes, dtype=np.float32)
        return audio_array
    except Exception as e:
        raise ValueError(f"Invalid audio data: {e}")


def audio_to_base64(audio_array: np.ndarray) -> str:
    """Convert numpy audio array to base64 string"""
    try:
        audio_float32 = audio_array.astype(np.float32)
        audio_bytes = audio_float32.tobytes()
        audio_base64 = base64.b64encode(audio_bytes).decode('utf-8')
        return audio_base64
    except Exception as e:
        raise ValueError(f"Failed to encode audio: {e}")


# Routes
@router.post("/process", response_model=ProcessAudioResponse)
async def process_audio(
    request: ProcessAudioRequest,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Process audio with full enhancement pipeline.
    
    Applies noise reduction, filtering, normalization, and VAD.
    Audio should be provided as base64-encoded float32 array.
    """
    try:
        # Decode audio
        audio_data = base64_to_audio(request.audio_base64)
        
        # Create config if provided
        config = None
        if request.config:
            config = AudioConfig(
                sample_rate=request.config.sample_rate,
                channels=request.config.channels,
                noise_reduce_enabled=request.config.noise_reduce_enabled,
                normalize_enabled=request.config.normalize_enabled,
                vad_enabled=request.config.vad_enabled,
                highpass_freq=request.config.highpass_freq,
                lowpass_freq=request.config.lowpass_freq,
                target_dbfs=request.config.target_dbfs
            )
        
        # Get processor
        processor = get_audio_processor(config)
        
        # Process audio
        processed, metadata = processor.process_audio(
            audio_data,
            sample_rate=request.sample_rate
        )
        
        # Encode processed audio
        processed_base64 = audio_to_base64(processed)
        
        logger.info(f"Audio processed: {len(metadata['processing_steps'])} steps")
        
        return ProcessAudioResponse(
            processed_audio_base64=processed_base64,
            metadata=metadata,
            success=True
        )
        
    except ValueError as e:
        logger.error(f"Invalid audio data: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Audio processing failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/reduce-noise")
async def reduce_noise(
    request: ProcessAudioRequest,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Apply noise reduction to audio.
    
    Uses spectral gating algorithm to remove background noise.
    """
    try:
        # Decode audio
        audio_data = base64_to_audio(request.audio_base64)
        
        # Get processor
        processor = get_audio_processor()
        
        # Apply noise reduction
        denoised = processor.reduce_noise(audio_data, request.sample_rate)
        
        # Encode result
        denoised_base64 = audio_to_base64(denoised)
        
        logger.info("Noise reduction applied")
        
        return {
            "denoised_audio_base64": denoised_base64,
            "original_length": len(audio_data),
            "processed_length": len(denoised),
            "success": True
        }
        
    except Exception as e:
        logger.error(f"Noise reduction failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/normalize")
async def normalize_audio(
    request: ProcessAudioRequest,
    target_dbfs: float = -20.0,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Normalize audio to target loudness.
    
    Args:
        target_dbfs: Target loudness in dBFS (default: -20.0)
    """
    try:
        # Decode audio
        audio_data = base64_to_audio(request.audio_base64)
        
        # Get processor
        processor = get_audio_processor()
        
        # Normalize
        normalized = processor.normalize_audio(audio_data, target_dbfs)
        
        # Encode result
        normalized_base64 = audio_to_base64(normalized)
        
        logger.info(f"Audio normalized to {target_dbfs} dBFS")
        
        return {
            "normalized_audio_base64": normalized_base64,
            "target_dbfs": target_dbfs,
            "success": True
        }
        
    except Exception as e:
        logger.error(f"Normalization failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/vad", response_model=VADResponse)
async def detect_voice_activity(
    request: VADRequest,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Detect voice activity in audio.
    
    Returns whether voice is present and confidence score.
    """
    try:
        # Decode audio
        audio_data = base64_to_audio(request.audio_base64)
        
        # Get processor
        processor = get_audio_processor()
        
        # Detect voice activity
        has_voice, confidence = processor.detect_voice_activity(
            audio_data,
            request.sample_rate,
            request.frame_duration
        )
        
        # Calculate energy
        energy = float(np.sqrt(np.mean(audio_data**2)))
        
        logger.info(f"VAD: voice={has_voice}, confidence={confidence:.2f}")
        
        return VADResponse(
            has_voice=has_voice,
            confidence=confidence,
            energy=energy
        )
        
    except Exception as e:
        logger.error(f"VAD failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/extract-noise-profile", response_model=NoiseProfileResponse)
async def extract_noise_profile(
    request: NoiseProfileRequest,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Extract noise profile from audio.
    
    Takes the first N seconds of audio as a noise sample.
    Can be used for targeted noise reduction.
    """
    try:
        # Decode audio
        audio_data = base64_to_audio(request.audio_base64)
        
        # Get processor
        processor = get_audio_processor()
        
        # Extract noise profile
        noise_profile = processor.extract_noise_profile(
            audio_data,
            request.duration_seconds,
            request.sample_rate
        )
        
        # Encode noise profile
        noise_profile_base64 = audio_to_base64(noise_profile)
        
        logger.info(f"Noise profile extracted: {len(noise_profile)} samples")
        
        return NoiseProfileResponse(
            noise_profile_base64=noise_profile_base64,
            duration_seconds=request.duration_seconds,
            num_samples=len(noise_profile)
        )
        
    except Exception as e:
        logger.error(f"Noise profile extraction failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/bandpass-filter")
async def apply_bandpass_filter(
    request: ProcessAudioRequest,
    lowcut: int = 80,
    highcut: int = 8000,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Apply bandpass filter to audio.
    
    Args:
        lowcut: Low cutoff frequency in Hz (default: 80)
        highcut: High cutoff frequency in Hz (default: 8000)
    """
    try:
        # Decode audio
        audio_data = base64_to_audio(request.audio_base64)
        
        # Get processor
        processor = get_audio_processor()
        
        # Apply filter
        filtered = processor.apply_bandpass_filter(
            audio_data,
            request.sample_rate,
            lowcut,
            highcut
        )
        
        # Encode result
        filtered_base64 = audio_to_base64(filtered)
        
        logger.info(f"Bandpass filter applied: {lowcut}-{highcut} Hz")
        
        return {
            "filtered_audio_base64": filtered_base64,
            "lowcut": lowcut,
            "highcut": highcut,
            "success": True
        }
        
    except Exception as e:
        logger.error(f"Filtering failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/statistics", response_model=AudioStatsResponse)
async def get_audio_statistics(
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get audio processor statistics and configuration.
    """
    try:
        processor = get_audio_processor()
        stats = processor.get_statistics()
        
        return AudioStatsResponse(**stats)
        
    except Exception as e:
        logger.error(f"Failed to get statistics: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/config")
async def update_audio_config(
    config: AudioConfigRequest,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Update audio processing configuration.
    
    Creates a new processor instance with the specified configuration.
    """
    try:
        new_config = AudioConfig(
            sample_rate=config.sample_rate,
            channels=config.channels,
            noise_reduce_enabled=config.noise_reduce_enabled,
            normalize_enabled=config.normalize_enabled,
            vad_enabled=config.vad_enabled,
            highpass_freq=config.highpass_freq,
            lowpass_freq=config.lowpass_freq,
            target_dbfs=config.target_dbfs
        )
        
        # Create new processor with config
        processor = get_audio_processor(new_config)
        
        logger.info("Audio configuration updated")
        
        return {
            "success": True,
            "message": "Audio configuration updated",
            "config": processor.get_statistics()["config"]
        }
        
    except Exception as e:
        logger.error(f"Failed to update config: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/test")
async def test_audio_processing(
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Test audio processing with synthetic signal.
    
    Generates a test signal and applies all processing steps.
    """
    try:
        # Generate test signal
        sample_rate = 16000
        duration = 1.0
        t = np.linspace(0, duration, int(sample_rate * duration))
        
        # Create test signal: 440 Hz sine wave + noise
        signal = np.sin(2 * np.pi * 440 * t) * 0.5
        noise = np.random.normal(0, 0.1, len(signal))
        noisy_signal = signal + noise
        
        # Get processor
        processor = get_audio_processor()
        
        # Process
        processed, metadata = processor.process_audio(noisy_signal, sample_rate)
        
        # Calculate SNR improvement
        signal_power = np.mean(signal**2)
        noise_power_before = np.mean((noisy_signal - signal)**2)
        noise_power_after = np.mean((processed - signal)**2)
        
        snr_before = 10 * np.log10(signal_power / noise_power_before) if noise_power_before > 0 else float('inf')
        snr_after = 10 * np.log10(signal_power / noise_power_after) if noise_power_after > 0 else float('inf')
        
        return {
            "success": True,
            "test_signal": {
                "sample_rate": sample_rate,
                "duration": duration,
                "length": len(noisy_signal)
            },
            "processing": metadata,
            "snr_improvement": {
                "before_db": float(snr_before),
                "after_db": float(snr_after),
                "improvement_db": float(snr_after - snr_before)
            }
        }
        
    except Exception as e:
        logger.error(f"Audio test failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))
