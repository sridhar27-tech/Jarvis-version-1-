"""
Text-to-Speech API Routes for JARVIS v2.0

Provides endpoints for Coqui TTS integration:
- Text synthesis with multiple voices
- Voice cloning from audio samples
- Speaker management
- Voice conversion
"""

from fastapi import APIRouter, HTTPException, UploadFile, File
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel
from typing import Optional, List, Dict
import logging
import os
import tempfile

from ..core.coqui_tts import (
    CoquiTTSEngine,
    create_coqui_tts,
    list_available_models
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/tts", tags=["tts"])


# Request/Response Models
class SynthesisRequest(BaseModel):
    """Request for text-to-speech synthesis"""
    text: str
    language: str = "english"
    speaker: Optional[str] = None
    speed: float = 1.0
    model: Optional[str] = None


class VoiceCloneRequest(BaseModel):
    """Request for voice cloning"""
    text: str
    language: str = "english"


class VoiceConversionRequest(BaseModel):
    """Request for voice conversion"""
    target_speaker: str


class SpeakerInfo(BaseModel):
    """Speaker information"""
    name: str
    language: str
    model: str


class TTSInfo(BaseModel):
    """TTS engine information"""
    language: str
    model: str
    gpu_enabled: bool
    multi_speaker: bool
    num_speakers: int
    current_speaker: Optional[str]
    available: bool


# Global TTS engine cache
_tts_engines: Dict[str, CoquiTTSEngine] = {}


def get_tts_engine(language: str = "english", model: Optional[str] = None) -> CoquiTTSEngine:
    """
    Get or create TTS engine for language.
    """
    cache_key = f"{language}:{model or 'default'}"
    
    if cache_key not in _tts_engines:
        engine = create_coqui_tts(language=language, model=model)
        
        if not engine:
            raise HTTPException(
                status_code=503,
                detail=f"Failed to initialize TTS engine for {language}"
            )
        
        _tts_engines[cache_key] = engine
    
    return _tts_engines[cache_key]


@router.post("/synthesize")
async def synthesize_speech(request: SynthesisRequest):
    """
    Synthesize speech from text.
    
    Returns audio file in WAV format.
    """
    try:
        # Get TTS engine
        engine = get_tts_engine(request.language, request.model)
        
        # Synthesize
        output_path = engine.synthesize(
            text=request.text,
            speaker=request.speaker,
            speed=request.speed
        )
        
        # Return audio file
        return FileResponse(
            output_path,
            media_type="audio/wav",
            filename="speech.wav",
            headers={
                "X-Language": request.language,
                "X-Speaker": request.speaker or "default"
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Synthesis error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/synthesize/bytes")
async def synthesize_speech_bytes(request: SynthesisRequest):
    """
    Synthesize speech and return as bytes in response.
    """
    try:
        # Get TTS engine
        engine = get_tts_engine(request.language, request.model)
        
        # Synthesize to bytes
        audio_bytes = engine.synthesize_to_bytes(
            text=request.text,
            speaker=request.speaker,
            speed=request.speed
        )
        
        # Return as streaming response
        return StreamingResponse(
            iter([audio_bytes]),
            media_type="audio/wav",
            headers={
                "X-Language": request.language,
                "X-Speaker": request.speaker or "default"
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Synthesis error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/clone")
async def clone_voice(
    text: str,
    reference_audio: UploadFile = File(...),
    language: str = "english"
):
    """
    Clone a voice from reference audio and synthesize text.
    
    Reference audio should be 3-10 seconds of clear speech.
    """
    try:
        # Validate file type
        if not reference_audio.filename.endswith(('.wav', '.mp3', '.flac')):
            raise HTTPException(
                status_code=400,
                detail="Audio file must be WAV, MP3, or FLAC"
            )
        
        # Save reference audio temporarily
        with tempfile.NamedTemporaryFile(delete=False, suffix='.wav') as tmp_ref:
            content = await reference_audio.read()
            tmp_ref.write(content)
            ref_path = tmp_ref.name
        
        try:
            # Get TTS engine
            engine = get_tts_engine(language)
            
            # Clone voice
            output_path = engine.clone_voice(
                text=text,
                reference_audio=ref_path
            )
            
            # Return cloned speech
            return FileResponse(
                output_path,
                media_type="audio/wav",
                filename="cloned_speech.wav",
                headers={"X-Voice-Cloned": "true"}
            )
            
        finally:
            # Clean up reference audio
            if os.path.exists(ref_path):
                os.unlink(ref_path)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Voice cloning error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/convert")
async def convert_voice(
    source_audio: UploadFile = File(...),
    target_speaker: str = "",
    language: str = "english"
):
    """
    Convert voice in audio file to different speaker.
    
    Requires multi-speaker model.
    """
    try:
        # Validate file type
        if not source_audio.filename.endswith(('.wav', '.mp3', '.flac')):
            raise HTTPException(
                status_code=400,
                detail="Audio file must be WAV, MP3, or FLAC"
            )
        
        # Save source audio temporarily
        with tempfile.NamedTemporaryFile(delete=False, suffix='.wav') as tmp_src:
            content = await source_audio.read()
            tmp_src.write(content)
            src_path = tmp_src.name
        
        try:
            # Get TTS engine
            engine = get_tts_engine(language)
            
            # Convert voice
            output_path = engine.convert_voice(
                source_audio=src_path,
                target_speaker=target_speaker
            )
            
            # Return converted audio
            return FileResponse(
                output_path,
                media_type="audio/wav",
                filename="converted_speech.wav",
                headers={"X-Target-Speaker": target_speaker}
            )
            
        finally:
            # Clean up source audio
            if os.path.exists(src_path):
                os.unlink(src_path)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Voice conversion error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/speakers", response_model=List[str])
async def list_speakers(language: str = "english", model: Optional[str] = None):
    """
    List available speakers for language.
    
    Only returns speakers if multi-speaker model is loaded.
    """
    try:
        # Get TTS engine
        engine = get_tts_engine(language, model)
        
        # Get speakers
        speakers = engine.list_speakers()
        
        return speakers
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error listing speakers: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/speaker/set")
async def set_active_speaker(language: str, speaker: str):
    """
    Set active speaker for synthesis.
    """
    try:
        # Get TTS engine
        engine = get_tts_engine(language)
        
        # Set speaker
        success = engine.set_speaker(speaker)
        
        if not success:
            raise HTTPException(
                status_code=400,
                detail=f"Could not set speaker '{speaker}'"
            )
        
        return {
            "success": True,
            "speaker": speaker,
            "language": language
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error setting speaker: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/info", response_model=TTSInfo)
async def get_tts_info(language: str = "english", model: Optional[str] = None):
    """
    Get TTS engine information.
    """
    try:
        # Get TTS engine
        engine = get_tts_engine(language, model)
        
        # Get info
        info = engine.get_info()
        
        return TTSInfo(**info)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting TTS info: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/models")
async def list_tts_models():
    """
    List all available TTS models organized by language.
    """
    try:
        models = list_available_models()
        
        return {
            "models": models,
            "total_languages": len(models),
            "total_models": sum(len(v) for v in models.values())
        }
        
    except Exception as e:
        logger.error(f"Error listing models: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/test")
async def test_tts(language: str = "english"):
    """
    Test TTS functionality with sample text.
    """
    try:
        # Get TTS engine
        engine = get_tts_engine(language)
        
        # Synthesize test text
        test_text = "Hello, this is a test of the Coqui text to speech system."
        output_path = engine.synthesize(test_text)
        
        # Check if file exists
        file_exists = os.path.exists(output_path)
        file_size = os.path.getsize(output_path) if file_exists else 0
        
        # Clean up
        if file_exists:
            os.unlink(output_path)
        
        return {
            "success": True,
            "language": language,
            "test_text": test_text,
            "audio_generated": file_exists,
            "audio_size_bytes": file_size,
            "engine_info": engine.get_info()
        }
        
    except Exception as e:
        logger.error(f"TTS test error: {e}")
        return {
            "success": False,
            "error": str(e),
            "language": language
        }


@router.delete("/cache/{language}")
async def clear_tts_cache(language: str):
    """
    Clear TTS engine cache for language to free memory.
    """
    try:
        cache_keys_to_remove = [k for k in _tts_engines.keys() if k.startswith(f"{language}:")]
        
        for key in cache_keys_to_remove:
            del _tts_engines[key]
        
        return {
            "success": True,
            "message": f"Cleared {len(cache_keys_to_remove)} TTS engines for {language}",
            "remaining_engines": len(_tts_engines)
        }
        
    except Exception as e:
        logger.error(f"Error clearing cache: {e}")
        raise HTTPException(status_code=500, detail=str(e))
