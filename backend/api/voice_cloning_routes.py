"""
Voice Cloning API Routes for JARVIS v2.0

Enhanced voice cloning with profile management, storage, and reuse.

Endpoints:
- POST /api/voice-cloning/profiles - Create voice profile
- GET /api/voice-cloning/profiles - List voice profiles
- GET /api/voice-cloning/profiles/{id} - Get profile details
- PATCH /api/voice-cloning/profiles/{id} - Update profile
- DELETE /api/voice-cloning/profiles/{id} - Delete profile
- POST /api/voice-cloning/profiles/{id}/synthesize - Synthesize with profile
- POST /api/voice-cloning/profiles/{id}/sample - Generate sample
- GET /api/voice-cloning/statistics - Get statistics
"""

from fastapi import APIRouter, HTTPException, UploadFile, File, Depends, Form
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import Optional, List, Dict
from sqlalchemy.orm import Session
import logging
import os
import tempfile

from ..core.voice_cloning_manager import (
    get_voice_cloning_manager,
    VoiceProfile
)
from ..core.coqui_tts import create_coqui_tts
from database import get_db
from auth import get_current_user

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/voice-cloning", tags=["voice-cloning"])


# Request/Response Models
class CreateProfileRequest(BaseModel):
    """Request to create voice profile"""
    name: str
    description: str = ""
    tags: List[str] = []
    language: str = "en"


class UpdateProfileRequest(BaseModel):
    """Request to update voice profile"""
    name: Optional[str] = None
    description: Optional[str] = None
    tags: Optional[List[str]] = None


class SynthesizeRequest(BaseModel):
    """Request to synthesize with profile"""
    text: str
    speed: float = 1.0


class ProfileResponse(BaseModel):
    """Voice profile response"""
    profile_id: str
    name: str
    description: str
    created_at: str
    tags: List[str]
    quality_score: float
    language: str
    has_audio: bool


class ProfileListResponse(BaseModel):
    """List of profiles response"""
    profiles: List[ProfileResponse]
    total: int
    filters_applied: Dict


class StatisticsResponse(BaseModel):
    """Statistics response"""
    total_profiles: int
    languages: Dict[str, int]
    average_quality: float
    storage_size_mb: float
    storage_path: str


# Helper functions
def profile_to_response(profile: VoiceProfile) -> ProfileResponse:
    """Convert VoiceProfile to response model"""
    return ProfileResponse(
        profile_id=profile.profile_id,
        name=profile.name,
        description=profile.description,
        created_at=profile.created_at,
        tags=profile.tags,
        quality_score=profile.quality_score,
        language=profile.language,
        has_audio=os.path.exists(profile.reference_audio_path) if profile.reference_audio_path else False
    )


# Routes
@router.post("/profiles", response_model=ProfileResponse)
async def create_voice_profile(
    name: str = Form(...),
    reference_audio: UploadFile = File(...),
    description: str = Form(""),
    tags: str = Form(""),  # Comma-separated tags
    language: str = Form("en"),
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Create a new voice profile from reference audio.
    
    Upload a clear audio sample (3-10 seconds recommended) to create a voice profile
    that can be reused for voice cloning.
    """
    try:
        # Validate file type
        if not reference_audio.filename.endswith(('.wav', '.mp3', '.flac', '.ogg')):
            raise HTTPException(
                status_code=400,
                detail="Audio file must be WAV, MP3, FLAC, or OGG"
            )
        
        # Save uploaded file temporarily
        with tempfile.NamedTemporaryFile(delete=False, suffix='.wav') as tmp_file:
            content = await reference_audio.read()
            tmp_file.write(content)
            tmp_path = tmp_file.name
        
        try:
            # Parse tags
            tag_list = [t.strip() for t in tags.split(',') if t.strip()]
            
            # Get manager
            manager = get_voice_cloning_manager()
            
            # Create profile
            profile = manager.create_profile(
                name=name,
                reference_audio=tmp_path,
                description=description,
                tags=tag_list,
                language=language
            )
            
            logger.info(f"User {current_user.id} created voice profile: {profile.profile_id}")
            
            return profile_to_response(profile)
            
        finally:
            # Clean up temp file
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to create voice profile: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/profiles", response_model=ProfileListResponse)
async def list_voice_profiles(
    language: Optional[str] = None,
    tags: Optional[str] = None,  # Comma-separated
    min_quality: float = 0.0,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    List all voice profiles with optional filters.
    """
    try:
        # Parse tags
        tag_list = [t.strip() for t in tags.split(',') if t.strip()] if tags else None
        
        # Get manager
        manager = get_voice_cloning_manager()
        
        # List profiles
        profiles = manager.list_profiles(
            language=language,
            tags=tag_list,
            min_quality=min_quality
        )
        
        # Convert to response models
        profile_responses = [profile_to_response(p) for p in profiles]
        
        return ProfileListResponse(
            profiles=profile_responses,
            total=len(profile_responses),
            filters_applied={
                "language": language,
                "tags": tag_list,
                "min_quality": min_quality
            }
        )
        
    except Exception as e:
        logger.error(f"Failed to list voice profiles: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/profiles/{profile_id}", response_model=ProfileResponse)
async def get_voice_profile(
    profile_id: str,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get voice profile details by ID.
    """
    try:
        # Get manager
        manager = get_voice_cloning_manager()
        
        # Get profile
        profile = manager.get_profile(profile_id)
        
        if not profile:
            raise HTTPException(
                status_code=404,
                detail=f"Voice profile not found: {profile_id}"
            )
        
        return profile_to_response(profile)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get voice profile: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.patch("/profiles/{profile_id}", response_model=ProfileResponse)
async def update_voice_profile(
    profile_id: str,
    update_data: UpdateProfileRequest,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Update voice profile metadata.
    """
    try:
        # Get manager
        manager = get_voice_cloning_manager()
        
        # Update profile
        success = manager.update_profile(
            profile_id=profile_id,
            name=update_data.name,
            description=update_data.description,
            tags=update_data.tags
        )
        
        if not success:
            raise HTTPException(
                status_code=404,
                detail=f"Voice profile not found: {profile_id}"
            )
        
        # Get updated profile
        profile = manager.get_profile(profile_id)
        
        logger.info(f"User {current_user.id} updated voice profile: {profile_id}")
        
        return profile_to_response(profile)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to update voice profile: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/profiles/{profile_id}")
async def delete_voice_profile(
    profile_id: str,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Delete voice profile.
    """
    try:
        # Get manager
        manager = get_voice_cloning_manager()
        
        # Delete profile
        success = manager.delete_profile(profile_id)
        
        if not success:
            raise HTTPException(
                status_code=404,
                detail=f"Voice profile not found: {profile_id}"
            )
        
        logger.info(f"User {current_user.id} deleted voice profile: {profile_id}")
        
        return {
            "success": True,
            "message": f"Voice profile {profile_id} deleted successfully"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to delete voice profile: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/profiles/{profile_id}/synthesize")
async def synthesize_with_profile(
    profile_id: str,
    request: SynthesizeRequest,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Synthesize speech using stored voice profile.
    
    Returns audio file in WAV format.
    """
    try:
        # Get manager
        manager = get_voice_cloning_manager()
        
        # Get profile
        profile = manager.get_profile(profile_id)
        
        if not profile:
            raise HTTPException(
                status_code=404,
                detail=f"Voice profile not found: {profile_id}"
            )
        
        # Create TTS engine
        tts_engine = create_coqui_tts(language=profile.language)
        
        if not tts_engine:
            raise HTTPException(
                status_code=503,
                detail="Failed to initialize TTS engine"
            )
        
        # Clone voice with profile
        output_path = manager.clone_with_profile(
            profile_id=profile_id,
            text=request.text,
            tts_engine=tts_engine
        )
        
        if not output_path or not os.path.exists(output_path):
            raise HTTPException(
                status_code=500,
                detail="Voice synthesis failed"
            )
        
        logger.info(f"User {current_user.id} synthesized with profile: {profile_id}")
        
        # Return audio file
        return FileResponse(
            output_path,
            media_type="audio/wav",
            filename=f"{profile.name}_speech.wav",
            headers={
                "X-Profile-ID": profile_id,
                "X-Profile-Name": profile.name,
                "X-Language": profile.language
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to synthesize with profile: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/profiles/{profile_id}/sample")
async def generate_profile_sample(
    profile_id: str,
    sample_text: str = "Hello, this is a voice sample from my cloned voice.",
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Generate sample audio for voice profile preview.
    
    Returns audio file in WAV format.
    """
    try:
        # Get manager
        manager = get_voice_cloning_manager()
        
        # Get profile
        profile = manager.get_profile(profile_id)
        
        if not profile:
            raise HTTPException(
                status_code=404,
                detail=f"Voice profile not found: {profile_id}"
            )
        
        # Create TTS engine
        tts_engine = create_coqui_tts(language=profile.language)
        
        if not tts_engine:
            raise HTTPException(
                status_code=503,
                detail="Failed to initialize TTS engine"
            )
        
        # Generate sample
        sample_path = manager.generate_sample(
            profile_id=profile_id,
            sample_text=sample_text,
            tts_engine=tts_engine
        )
        
        if not sample_path or not os.path.exists(sample_path):
            raise HTTPException(
                status_code=500,
                detail="Sample generation failed"
            )
        
        logger.info(f"Generated sample for profile: {profile_id}")
        
        # Return audio file
        return FileResponse(
            sample_path,
            media_type="audio/wav",
            filename=f"{profile.name}_sample.wav",
            headers={
                "X-Profile-ID": profile_id,
                "X-Profile-Name": profile.name,
                "X-Sample": "true"
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to generate sample: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/profiles/{profile_id}/audio")
async def get_profile_reference_audio(
    profile_id: str,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get reference audio file for profile.
    """
    try:
        # Get manager
        manager = get_voice_cloning_manager()
        
        # Get profile
        profile = manager.get_profile(profile_id)
        
        if not profile:
            raise HTTPException(
                status_code=404,
                detail=f"Voice profile not found: {profile_id}"
            )
        
        if not profile.reference_audio_path or not os.path.exists(profile.reference_audio_path):
            raise HTTPException(
                status_code=404,
                detail="Reference audio not found"
            )
        
        # Return audio file
        return FileResponse(
            profile.reference_audio_path,
            media_type="audio/wav",
            filename=f"{profile.name}_reference.wav",
            headers={
                "X-Profile-ID": profile_id,
                "X-Profile-Name": profile.name,
                "X-Reference-Audio": "true"
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get reference audio: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/statistics", response_model=StatisticsResponse)
async def get_voice_cloning_statistics(
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get voice cloning system statistics.
    """
    try:
        # Get manager
        manager = get_voice_cloning_manager()
        
        # Get statistics
        stats = manager.get_statistics()
        
        return StatisticsResponse(**stats)
        
    except Exception as e:
        logger.error(f"Failed to get statistics: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/languages")
async def get_supported_languages(
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get list of supported languages for voice cloning.
    """
    languages = {
        "en": {
            "name": "English",
            "code": "en",
            "variants": ["en-US", "en-GB", "en-AU"],
            "quality": "excellent"
        },
        "es": {
            "name": "Spanish",
            "code": "es",
            "variants": ["es-ES", "es-MX"],
            "quality": "excellent"
        },
        "fr": {
            "name": "French",
            "code": "fr",
            "variants": ["fr-FR", "fr-CA"],
            "quality": "excellent"
        },
        "de": {
            "name": "German",
            "code": "de",
            "variants": ["de-DE"],
            "quality": "excellent"
        },
        "hi": {
            "name": "Hindi",
            "code": "hi",
            "variants": ["hi-IN"],
            "quality": "good"
        },
        "it": {
            "name": "Italian",
            "code": "it",
            "variants": ["it-IT"],
            "quality": "good"
        },
        "pt": {
            "name": "Portuguese",
            "code": "pt",
            "variants": ["pt-BR", "pt-PT"],
            "quality": "good"
        },
        "ru": {
            "name": "Russian",
            "code": "ru",
            "variants": ["ru-RU"],
            "quality": "good"
        },
        "ja": {
            "name": "Japanese",
            "code": "ja",
            "variants": ["ja-JP"],
            "quality": "good"
        },
        "zh": {
            "name": "Chinese",
            "code": "zh",
            "variants": ["zh-CN", "zh-TW"],
            "quality": "good"
        }
    }
    
    return {
        "languages": languages,
        "total": len(languages),
        "note": "Quality ratings: excellent, good, fair"
    }


@router.post("/test")
async def test_voice_cloning(
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Test voice cloning system functionality.
    """
    try:
        # Get manager
        manager = get_voice_cloning_manager()
        
        # Get statistics
        stats = manager.get_statistics()
        
        # Check TTS availability
        from ..core.coqui_tts import create_coqui_tts
        tts_engine = create_coqui_tts(language="english")
        
        tts_available = tts_engine is not None and tts_engine.is_available()
        
        return {
            "success": True,
            "manager_initialized": True,
            "tts_available": tts_available,
            "statistics": stats,
            "message": "Voice cloning system is operational"
        }
        
    except Exception as e:
        logger.error(f"Voice cloning test failed: {e}")
        return {
            "success": False,
            "error": str(e),
            "message": "Voice cloning system test failed"
        }
