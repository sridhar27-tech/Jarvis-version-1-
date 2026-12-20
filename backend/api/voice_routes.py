"""
Voice and Wake Word API Routes
Manage voice settings, wake word detection, and voice interaction
"""

from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List

from database import get_db, crud
from auth import get_current_user

router = APIRouter(prefix="/voice", tags=["Voice"])


# Global wake word detector instance (will be initialized on first use)
_wake_word_detector = None


# ==================== Request/Response Models ====================

class WakeWordConfig(BaseModel):
    """Wake word configuration"""
    wake_word: str = "jarvis"
    backend: str = "vosk"  # porcupine, vosk, snowboy
    sensitivity: float = 0.5
    enabled: bool = True


class WakeWordStatus(BaseModel):
    """Wake word detection status"""
    enabled: bool
    is_listening: bool
    wake_word: str
    backend: str
    sensitivity: float


class VoiceSettings(BaseModel):
    """Voice settings"""
    language: Optional[str] = "en"
    speed: Optional[int] = 150
    gender: Optional[str] = "male"
    volume: Optional[float] = 1.0


# ==================== Routes ====================

@router.get("/wake-word/status", response_model=WakeWordStatus)
async def get_wake_word_status(
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get current wake word detection status
    """
    global _wake_word_detector
    
    # Get user settings
    settings = crud.get_user_settings(db, current_user.id)
    wake_word = settings.wake_word if settings else "hey jarvis"
    
    if _wake_word_detector:
        return WakeWordStatus(
            enabled=True,
            is_listening=_wake_word_detector.is_listening,
            wake_word=_wake_word_detector.wake_word,
            backend=_wake_word_detector.backend,
            sensitivity=_wake_word_detector.sensitivity
        )
    else:
        return WakeWordStatus(
            enabled=False,
            is_listening=False,
            wake_word=wake_word,
            backend="vosk",
            sensitivity=0.5
        )


@router.post("/wake-word/configure", response_model=dict)
async def configure_wake_word(
    config: WakeWordConfig,
    save_to_settings: bool = True,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Configure wake word detection settings
    """
    global _wake_word_detector
    
    try:
        # Import here to avoid loading dependencies if not needed
        from core.wake_word_detector import create_wake_word_detector
        
        # Stop existing detector if running
        if _wake_word_detector:
            _wake_word_detector.stop_listening()
        
        # Create new detector
        _wake_word_detector = create_wake_word_detector(
            wake_word=config.wake_word,
            sensitivity=config.sensitivity,
            backend=config.backend
        )
        
        # Save to user settings if requested
        if save_to_settings:
            settings = crud.get_user_settings(db, current_user.id)
            if settings:
                crud.update_user_settings(
                    db,
                    current_user.id,
                    wake_word=config.wake_word
                )
        
        return {
            "success": True,
            "message": f"Wake word configured: '{config.wake_word}'",
            "config": {
                "wake_word": config.wake_word,
                "backend": config.backend,
                "sensitivity": config.sensitivity,
                "saved_to_settings": save_to_settings
            }
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to configure wake word: {str(e)}"
        )


@router.post("/wake-word/start", response_model=dict)
async def start_wake_word_detection(
    background_tasks: BackgroundTasks,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Start listening for wake word
    """
    global _wake_word_detector
    
    # Create detector if it doesn't exist
    if not _wake_word_detector:
        # Get user's wake word preference
        settings = crud.get_user_settings(db, current_user.id)
        wake_word = settings.wake_word if settings else "jarvis"
        
        try:
            from core.wake_word_detector import create_wake_word_detector
            
            _wake_word_detector = create_wake_word_detector(
                wake_word=wake_word.replace("hey ", "").replace("ok ", ""),
                sensitivity=0.5,
                backend="vosk"
            )
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to create wake word detector: {str(e)}"
            )
    
    # Start listening
    if _wake_word_detector.is_listening:
        return {
            "success": False,
            "message": "Wake word detection is already running",
            "is_listening": True
        }
    
    success = _wake_word_detector.start_listening()
    
    if success:
        return {
            "success": True,
            "message": f"Started listening for wake word '{_wake_word_detector.wake_word}'",
            "is_listening": True,
            "wake_word": _wake_word_detector.wake_word
        }
    else:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to start wake word detection"
        )


@router.post("/wake-word/stop", response_model=dict)
async def stop_wake_word_detection(
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Stop listening for wake word
    """
    global _wake_word_detector
    
    if not _wake_word_detector:
        return {
            "success": False,
            "message": "Wake word detection is not initialized",
            "is_listening": False
        }
    
    if not _wake_word_detector.is_listening:
        return {
            "success": False,
            "message": "Wake word detection is not running",
            "is_listening": False
        }
    
    _wake_word_detector.stop_listening()
    
    return {
        "success": True,
        "message": "Stopped wake word detection",
        "is_listening": False
    }


@router.get("/settings", response_model=dict)
async def get_voice_settings(
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get user's voice settings
    """
    settings = crud.get_user_settings(db, current_user.id)
    
    if not settings:
        return {
            "language": "en",
            "speed": 150,
            "gender": "male",
            "wake_word": "hey jarvis",
            "voice_enabled": True
        }
    
    return {
        "language": settings.voice_language,
        "speed": settings.voice_speed,
        "gender": settings.voice_gender,
        "wake_word": settings.wake_word,
        "voice_enabled": settings.voice_enabled
    }


@router.patch("/settings", response_model=dict)
async def update_voice_settings(
    voice_settings: VoiceSettings,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Update voice settings
    """
    updates = {}
    
    if voice_settings.language:
        updates["voice_language"] = voice_settings.language
    if voice_settings.speed:
        updates["voice_speed"] = voice_settings.speed
    if voice_settings.gender:
        updates["voice_gender"] = voice_settings.gender
    
    if not updates:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No settings to update"
        )
    
    # Update settings
    settings = crud.get_user_settings(db, current_user.id)
    
    if settings:
        crud.update_user_settings(db, current_user.id, **updates)
    else:
        # Create settings if they don't exist
        crud.create_user_settings(db, user_id=current_user.id, **updates)
    
    return {
        "success": True,
        "message": "Voice settings updated",
        "updated_fields": list(updates.keys())
    }


@router.get("/languages", response_model=dict)
async def get_supported_languages(
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get list of supported voice languages
    """
    languages = {
        "en": {"name": "English", "variants": ["en-US", "en-GB", "en-AU"]},
        "es": {"name": "Spanish", "variants": ["es-ES", "es-MX"]},
        "fr": {"name": "French", "variants": ["fr-FR", "fr-CA"]},
        "de": {"name": "German", "variants": ["de-DE"]},
        "hi": {"name": "Hindi", "variants": ["hi-IN"]},
        "zh": {"name": "Chinese", "variants": ["zh-CN", "zh-TW"]},
        "ja": {"name": "Japanese", "variants": ["ja-JP"]},
        "ko": {"name": "Korean", "variants": ["ko-KR"]}
    }
    
    return {
        "supported_languages": languages,
        "total": len(languages)
    }


@router.get("/wake-words", response_model=dict)
async def get_available_wake_words(
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get list of available wake words
    """
    wake_words = {
        "jarvis": {"name": "JARVIS", "description": "Classic AI assistant wake word"},
        "computer": {"name": "Computer", "description": "Star Trek style"},
        "hey jarvis": {"name": "Hey JARVIS", "description": "Natural greeting"},
        "ok jarvis": {"name": "OK JARVIS", "description": "Command style"},
        "assistant": {"name": "Assistant", "description": "Generic wake word"}
    }
    
    return {
        "available_wake_words": wake_words,
        "total": len(wake_words),
        "note": "Custom wake words can be trained for Porcupine backend"
    }
