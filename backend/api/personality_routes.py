"""
Personality Mode API Routes
Manage JARVIS personality modes and system prompt templates
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, Dict, List

from database import get_db, crud
from auth import get_current_user
from core.personality import personality_system, PersonalityMode
from core.brain import brain

router = APIRouter(prefix="/personality", tags=["Personality"])


# ==================== Request/Response Models ====================

class PersonalityModeSet(BaseModel):
    """Set personality mode"""
    mode: PersonalityMode


class PersonalityResponse(BaseModel):
    """Personality mode information"""
    mode: str
    name: str
    description: str
    traits: List[str]
    is_current: bool


class PersonalityListResponse(BaseModel):
    """List of available personality modes"""
    current_mode: str
    available_modes: Dict[str, Dict]


class PersonalityGuidelinesResponse(BaseModel):
    """Response guidelines for a personality mode"""
    mode: str
    guidelines: Dict


# ==================== Routes ====================

@router.get("/modes", response_model=PersonalityListResponse)
async def get_personality_modes(
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get all available personality modes
    """
    current_mode = brain.get_personality_mode()
    available_modes = personality_system.get_available_modes()
    
    return PersonalityListResponse(
        current_mode=current_mode.value,
        available_modes=available_modes
    )


@router.get("/modes/{mode}", response_model=PersonalityResponse)
async def get_personality_mode_info(
    mode: PersonalityMode,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get detailed information about a specific personality mode
    """
    mode_info = personality_system.get_mode_info(mode)
    
    if not mode_info:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Personality mode '{mode}' not found"
        )
    
    return PersonalityResponse(**mode_info)


@router.get("/current", response_model=dict)
async def get_current_personality_mode(
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get the current active personality mode
    """
    current_mode = brain.get_personality_mode()
    mode_info = personality_system.get_mode_info(current_mode)
    
    # Also get user's saved preference
    user_settings = crud.get_user_settings(db, current_user.id)
    saved_mode = user_settings.personality_mode if user_settings else "professional"
    
    return {
        "current_mode": current_mode.value,
        "mode_info": mode_info,
        "user_preference": saved_mode,
        "is_using_preference": current_mode.value == saved_mode
    }


@router.post("/set", response_model=dict)
async def set_personality_mode(
    mode_data: PersonalityModeSet,
    save_preference: bool = True,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Set the personality mode for JARVIS responses
    """
    # Set the mode in the brain
    success = brain.set_personality_mode(mode_data.mode)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to set personality mode to '{mode_data.mode}'"
        )
    
    # Save to user settings if requested
    if save_preference:
        user_settings = crud.get_user_settings(db, current_user.id)
        
        if user_settings:
            crud.update_user_settings(
                db,
                current_user.id,
                personality_mode=mode_data.mode.value
            )
        else:
            # Create settings if they don't exist
            crud.create_user_settings(
                db,
                user_id=current_user.id,
                personality_mode=mode_data.mode.value
            )
    
    mode_info = personality_system.get_mode_info(mode_data.mode)
    
    return {
        "success": True,
        "mode": mode_data.mode.value,
        "mode_info": mode_info,
        "saved_to_preferences": save_preference,
        "message": f"Personality mode set to {mode_info['name']}"
    }


@router.get("/guidelines", response_model=PersonalityGuidelinesResponse)
async def get_response_guidelines(
    mode: Optional[PersonalityMode] = None,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get response guidelines for a personality mode
    """
    guidelines = personality_system.get_response_guidelines(mode)
    actual_mode = mode or brain.get_personality_mode()
    
    return PersonalityGuidelinesResponse(
        mode=actual_mode.value,
        guidelines=guidelines
    )


@router.get("/prompt", response_model=dict)
async def get_system_prompt(
    mode: Optional[PersonalityMode] = None,
    include_preferences: bool = False,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get the system prompt for a personality mode
    
    Note: This is primarily for debugging and understanding how JARVIS is configured.
    """
    actual_mode = mode or brain.get_personality_mode()
    
    if include_preferences:
        # Get user settings
        user_settings = crud.get_user_settings(db, current_user.id)
        
        preferences = {}
        if user_settings:
            preferences = {
                "response_length": user_settings.response_length,
                "voice_language": user_settings.voice_language,
            }
        
        prompt = personality_system.customize_prompt(
            mode=actual_mode,
            user_preferences=preferences
        )
    else:
        prompt = personality_system.get_system_prompt(actual_mode)
    
    return {
        "mode": actual_mode.value,
        "system_prompt": prompt,
        "includes_user_preferences": include_preferences,
        "prompt_length": len(prompt)
    }


@router.post("/test", response_model=dict)
async def test_personality_mode(
    mode: PersonalityMode,
    test_query: str = "Tell me about artificial intelligence",
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Test a personality mode with a sample query
    
    This temporarily uses the specified mode without changing the user's preference.
    """
    # Import brain for testing
    from core.brain import brain
    
    # Generate response with the specified mode
    response = brain.think(
        query=test_query,
        personality_mode=mode
    )
    
    mode_info = personality_system.get_mode_info(mode)
    
    return {
        "mode": mode.value,
        "mode_info": mode_info,
        "query": test_query,
        "response": response,
        "note": "This was a test. Your current mode has not been changed."
    }


@router.post("/reset", response_model=dict)
async def reset_personality_mode(
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Reset personality mode to default (Professional)
    """
    brain.set_personality_mode(PersonalityMode.PROFESSIONAL)
    
    # Update user settings
    user_settings = crud.get_user_settings(db, current_user.id)
    if user_settings:
        crud.update_user_settings(
            db,
            current_user.id,
            personality_mode="professional"
        )
    
    return {
        "success": True,
        "mode": "professional",
        "message": "Personality mode reset to Professional"
    }
