"""
User Management API Routes
User profile, settings, and preferences management
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, Dict, Any
from datetime import datetime

from database import get_db, crud
from auth import get_current_user

router = APIRouter(prefix="/users", tags=["Users"])


# ==================== Request/Response Models ====================

class UserSettingsUpdate(BaseModel):
    """Update user settings"""
    preferred_model: Optional[str] = None
    personality_mode: Optional[str] = None
    response_length: Optional[str] = None
    voice_enabled: Optional[bool] = None
    voice_language: Optional[str] = None
    voice_speed: Optional[int] = None
    voice_gender: Optional[str] = None
    wake_word: Optional[str] = None
    theme: Optional[str] = None
    notifications_enabled: Optional[bool] = None
    sound_effects: Optional[bool] = None
    store_conversations: Optional[bool] = None
    analytics_enabled: Optional[bool] = None


class IntegrationConfig(BaseModel):
    """Integration configuration"""
    enabled: bool
    config: Dict[str, Any]


class UserSettingsResponse(BaseModel):
    """User settings response"""
    id: str
    user_id: str
    preferred_model: str
    personality_mode: str
    response_length: str
    voice_enabled: bool
    voice_language: str
    voice_speed: int
    voice_gender: str
    wake_word: str
    theme: str
    notifications_enabled: bool
    sound_effects: bool
    store_conversations: bool
    analytics_enabled: bool
    integrations: Dict[str, Any]
    created_at: datetime
    updated_at: Optional[datetime]
    
    class Config:
        from_attributes = True


class UserProfileUpdate(BaseModel):
    """Update user profile"""
    full_name: Optional[str] = None
    email: Optional[str] = None


class UserStatsResponse(BaseModel):
    """User statistics"""
    user_id: str
    username: str
    total_conversations: int
    active_conversations: int
    total_messages: int
    created_at: datetime
    last_login: Optional[datetime]


# ==================== Routes ====================

@router.get("/me/settings", response_model=UserSettingsResponse)
async def get_user_settings(
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get current user's settings
    """
    settings = crud.get_user_settings(db, current_user.id)
    
    if not settings:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User settings not found"
        )
    
    return settings


@router.patch("/me/settings", response_model=UserSettingsResponse)
async def update_user_settings_endpoint(
    settings_data: UserSettingsUpdate,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Update current user's settings
    """
    # Get only non-None values
    updates = {k: v for k, v in settings_data.dict().items() if v is not None}
    
    if not updates:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No settings to update"
        )
    
    settings = crud.update_user_settings(db, current_user.id, **updates)
    
    if not settings:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User settings not found"
        )
    
    return settings


@router.put("/me/integrations/{service}", response_model=dict)
async def update_integration(
    service: str,
    integration_data: IntegrationConfig,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Update integration configuration for a service
    
    - **service**: Service name (e.g., 'spotify', 'google_calendar', 'home_assistant')
    - **enabled**: Whether the integration is enabled
    - **config**: Service-specific configuration
    """
    settings = crud.update_integration_settings(
        db,
        current_user.id,
        service,
        integration_data.dict()
    )
    
    if not settings:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User settings not found"
        )
    
    return {
        "service": service,
        "message": f"Integration '{service}' updated successfully"
    }


@router.get("/me/integrations/{service}", response_model=dict)
async def get_integration(
    service: str,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get integration configuration for a service
    """
    config = crud.get_integration_config(db, current_user.id, service)
    
    if config is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Integration '{service}' not found"
        )
    
    return {
        "service": service,
        "config": config
    }


@router.patch("/me/profile", response_model=dict)
async def update_user_profile(
    profile_data: UserProfileUpdate,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Update current user's profile
    """
    updates = {k: v for k, v in profile_data.dict().items() if v is not None}
    
    if not updates:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No profile data to update"
        )
    
    # Check if email is being changed and already exists
    if "email" in updates:
        existing_user = crud.get_user_by_email(db, updates["email"])
        if existing_user and existing_user.id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already in use"
            )
    
    user = crud.update_user(db, current_user.id, **updates)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    return {
        "message": "Profile updated successfully",
        "updated_fields": list(updates.keys())
    }


@router.get("/me/stats", response_model=UserStatsResponse)
async def get_user_stats(
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get current user's statistics
    """
    stats = crud.get_user_stats(db, current_user.id)
    
    if not stats:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User statistics not found"
        )
    
    return stats
