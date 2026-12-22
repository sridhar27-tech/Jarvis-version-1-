"""
Google Calendar API Routes for JARVIS v2.0

OAuth2 authentication endpoints:
- GET /integrations/google/calendar/auth - Start OAuth flow
- GET /integrations/google/callback - Handle OAuth callback
- GET /integrations/google/calendar/status - Check auth status
- DELETE /integrations/google/calendar/revoke - Revoke access

This module provides the OAuth2 authentication layer.
Calendar CRUD operations will be added in commit 75.
"""

from fastapi import APIRouter, HTTPException, Query, Depends
from fastapi.responses import RedirectResponse, JSONResponse
from typing import Optional
import logging

from ..integrations.google_calendar import get_calendar_client
from ..auth.jwt_handler import get_current_user
from ..database.models import User

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/integrations/google/calendar", tags=["Google Calendar"])


@router.get("/auth")
async def start_google_calendar_auth(
    current_user: User = Depends(get_current_user)
):
    """
    Start Google Calendar OAuth2 authentication flow.
    
    Returns authorization URL to redirect user to Google consent screen.
    
    Returns:
        - auth_url: URL to redirect user to
        - message: Instructions for user
    """
    try:
        client = get_calendar_client()
        
        if not client.is_configured():
            raise HTTPException(
                status_code=503,
                detail={
                    "error": "Google Calendar not configured",
                    "message": "Please configure GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET in .env file",
                    "setup_guide": "https://developers.google.com/calendar/api/quickstart/python"
                }
            )
        
        # Generate auth URL with user ID as state
        auth_url = client.get_auth_url(current_user.id, state=str(current_user.id))
        
        logger.info(f"Started Google Calendar auth for user {current_user.id}")
        
        return {
            "auth_url": auth_url,
            "message": "Please visit the auth_url to authorize JARVIS to access your Google Calendar",
            "user_id": current_user.id,
            "instructions": [
                "1. Visit the auth_url in your browser",
                "2. Sign in to your Google account",
                "3. Grant calendar access permissions",
                "4. You will be redirected back to JARVIS"
            ]
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to start Google Calendar auth: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Authentication failed: {str(e)}")


@router.get("/callback")
async def google_calendar_callback(
    code: str = Query(..., description="Authorization code from Google"),
    state: str = Query(..., description="User ID passed in state parameter"),
    error: Optional[str] = Query(None, description="Error from OAuth flow")
):
    """
    Handle OAuth2 callback from Google.
    
    This endpoint receives the authorization code and exchanges it for tokens.
    
    Query Parameters:
        - code: Authorization code from Google
        - state: User ID (passed as state in auth URL)
        - error: Error message if authorization failed
    
    Returns:
        Redirect to frontend with success or error message
    """
    try:
        # Check for OAuth errors
        if error:
            logger.error(f"Google OAuth error: {error}")
            return RedirectResponse(
                url=f"http://localhost:3000/settings/integrations?google_calendar_error={error}",
                status_code=302
            )
        
        # Extract user ID from state
        try:
            user_id = int(state)
        except (ValueError, TypeError):
            raise HTTPException(status_code=400, detail="Invalid state parameter")
        
        # Exchange code for tokens
        client = get_calendar_client()
        result = client.handle_oauth_callback(user_id, code)
        
        logger.info(f"Google Calendar authenticated for user {user_id}")
        
        # Redirect to frontend settings with success message
        calendar_count = result.get('calendar_info', {}).get('calendar_count', 0)
        return RedirectResponse(
            url=f"http://localhost:3000/settings/integrations?google_calendar_success=true&calendars={calendar_count}",
            status_code=302
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Google Calendar callback failed: {str(e)}")
        return RedirectResponse(
            url=f"http://localhost:3000/settings/integrations?google_calendar_error={str(e)}",
            status_code=302
        )


@router.get("/status")
async def get_google_calendar_status(
    current_user: User = Depends(get_current_user)
):
    """
    Get Google Calendar authentication status for current user.
    
    Returns:
        - configured: Whether Google Calendar is configured
        - authenticated: Whether user has authenticated
        - valid: Whether token is still valid
        - calendar_info: Basic calendar information
        - expires_at: Token expiration time
    """
    try:
        client = get_calendar_client()
        status = client.get_auth_status(current_user.id)
        
        return {
            "user_id": current_user.id,
            "username": current_user.username,
            **status
        }
        
    except Exception as e:
        logger.error(f"Failed to get Google Calendar status: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Status check failed: {str(e)}")


@router.delete("/revoke")
async def revoke_google_calendar_access(
    current_user: User = Depends(get_current_user)
):
    """
    Revoke Google Calendar access and delete stored tokens.
    
    This removes JARVIS's access to the user's Google Calendar.
    User will need to re-authenticate to use calendar features again.
    
    Returns:
        - success: Whether revocation was successful
        - message: Status message
    """
    try:
        client = get_calendar_client()
        success = client.revoke_access(current_user.id)
        
        if success:
            logger.info(f"Revoked Google Calendar access for user {current_user.id}")
            return {
                "success": True,
                "message": "Google Calendar access revoked successfully",
                "user_id": current_user.id
            }
        else:
            raise HTTPException(
                status_code=500,
                detail="Failed to revoke access"
            )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to revoke Google Calendar access: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Revocation failed: {str(e)}")


@router.get("/info")
async def get_google_calendar_info(
    current_user: User = Depends(get_current_user)
):
    """
    Get information about Google Calendar integration.
    
    Returns setup instructions and feature list.
    """
    client = get_calendar_client()
    is_authenticated = client.is_authenticated(current_user.id)
    
    return {
        "integration": "Google Calendar",
        "version": "v3",
        "configured": client.is_configured(),
        "authenticated": is_authenticated,
        "user_id": current_user.id,
        "features": [
            "OAuth2 authentication with Google",
            "Secure token storage and auto-refresh",
            "Multi-calendar support",
            "Event creation and management (coming in next commit)",
            "Smart scheduling and conflict detection (coming soon)",
            "Natural language event parsing (coming soon)"
        ],
        "setup_instructions": {
            "1": "Go to Google Cloud Console: https://console.cloud.google.com/",
            "2": "Create a new project or select existing",
            "3": "Enable Google Calendar API",
            "4": "Create OAuth 2.0 credentials (Web application)",
            "5": "Add authorized redirect URI: http://localhost:8000/integrations/google/callback",
            "6": "Copy Client ID and Client Secret to .env file",
            "7": "Restart JARVIS backend",
            "8": "Call /integrations/google/calendar/auth to authenticate"
        },
        "required_env_vars": {
            "GOOGLE_CLIENT_ID": "Your OAuth2 Client ID",
            "GOOGLE_CLIENT_SECRET": "Your OAuth2 Client Secret",
            "GOOGLE_REDIRECT_URI": "http://localhost:8000/integrations/google/callback (optional)"
        },
        "api_endpoints": {
            "auth": "GET /integrations/google/calendar/auth - Start OAuth flow",
            "callback": "GET /integrations/google/callback - OAuth callback handler",
            "status": "GET /integrations/google/calendar/status - Check auth status",
            "revoke": "DELETE /integrations/google/calendar/revoke - Revoke access",
            "info": "GET /integrations/google/calendar/info - Integration info"
        }
    }
