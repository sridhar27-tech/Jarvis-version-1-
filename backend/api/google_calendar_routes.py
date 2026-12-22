"""
Google Calendar API Routes for JARVIS v2.0

OAuth2 authentication endpoints and calendar CRUD operations.

Commit 74: OAuth2 authentication flow and client setup
Commit 75: Calendar event CRUD operations
"""

from fastapi import APIRouter, HTTPException, Query, Depends
from fastapi.responses import RedirectResponse, JSONResponse
from typing import Optional
import logging
from datetime import datetime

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


# ============================================================
# CALENDAR EVENT CRUD ENDPOINTS (Commit 75)
# ============================================================

@router.post("/events")
async def create_calendar_event(
    event_data: dict,
    calendar_id: str = Query("primary", description="Calendar ID (default: primary)"),
    current_user: User = Depends(get_current_user)
):
    """
    Create a new calendar event.
    
    Request Body:
        - summary: Event title (required)
        - description: Event description (optional)
        - location: Event location (optional)
        - start: Start time in ISO format (required)
        - end: End time in ISO format (required)
        - attendees: List of email addresses (optional)
        - reminders: Reminder settings (optional)
    
    Example body:
    {
        "summary": "Team Meeting",
        "description": "Weekly team sync",
        "location": "Conference Room A",
        "start": {"dateTime": "2024-01-15T14:00:00", "timeZone": "America/New_York"},
        "end": {"dateTime": "2024-01-15T15:00:00", "timeZone": "America/New_York"},
        "attendees": [
            {"email": "john@example.com"},
            {"email": "jane@example.com"}
        ]
    }
    """
    try:
        client = get_calendar_client()
        
        # Validate required fields
        required_fields = ["summary", "start", "end"]
        for field in required_fields:
            if field not in event_data:
                raise HTTPException(
                    status_code=400,
                    detail=f"Missing required field: {field}"
                )
        
        event = client.create_event(
            user_id=current_user.id,
            event_data=event_data,
            calendar_id=calendar_id
        )
        
        logger.info(f"Created calendar event for user {current_user.id}: {event.get('id')}")
        
        return {
            "success": True,
            "message": "Event created successfully",
            "event": event,
            "event_id": event.get("id"),
            "html_link": event.get("htmlLink"),
            "user_id": current_user.id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to create calendar event: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to create event: {str(e)}")


@router.get("/events/{event_id}")
async def get_calendar_event(
    event_id: str,
    calendar_id: str = Query("primary", description="Calendar ID (default: primary)"),
    current_user: User = Depends(get_current_user)
):
    """
    Get a specific calendar event by ID.
    """
    try:
        client = get_calendar_client()
        
        event = client.get_event(
            user_id=current_user.id,
            event_id=event_id,
            calendar_id=calendar_id
        )
        
        return {
            "success": True,
            "event": event,
            "event_id": event_id,
            "user_id": current_user.id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get calendar event: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get event: {str(e)}")


@router.put("/events/{event_id}")
async def update_calendar_event(
    event_id: str,
    event_data: dict,
    calendar_id: str = Query("primary", description="Calendar ID (default: primary)"),
    current_user: User = Depends(get_current_user)
):
    """
    Update an existing calendar event.
    
    Request Body: Same as create event, but only include fields to update.
    """
    try:
        client = get_calendar_client()
        
        event = client.update_event(
            user_id=current_user.id,
            event_id=event_id,
            event_data=event_data,
            calendar_id=calendar_id
        )
        
        logger.info(f"Updated calendar event for user {current_user.id}: {event_id}")
        
        return {
            "success": True,
            "message": "Event updated successfully",
            "event": event,
            "event_id": event_id,
            "user_id": current_user.id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to update calendar event: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to update event: {str(e)}")


@router.delete("/events/{event_id}")
async def delete_calendar_event(
    event_id: str,
    calendar_id: str = Query("primary", description="Calendar ID (default: primary)"),
    current_user: User = Depends(get_current_user)
):
    """
    Delete a calendar event by ID.
    """
    try:
        client = get_calendar_client()
        
        success = client.delete_event(
            user_id=current_user.id,
            event_id=event_id,
            calendar_id=calendar_id
        )
        
        if success:
            logger.info(f"Deleted calendar event for user {current_user.id}: {event_id}")
            return {
                "success": True,
                "message": "Event deleted successfully",
                "event_id": event_id,
                "user_id": current_user.id
            }
        else:
            raise HTTPException(status_code=500, detail="Failed to delete event")
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to delete calendar event: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to delete event: {str(e)}")


@router.get("/events")
async def list_calendar_events(
    time_min: str = Query(None, description="Start time in ISO format (e.g., 2024-01-15T00:00:00Z)"),
    time_max: str = Query(None, description="End time in ISO format (e.g., 2024-01-22T23:59:59Z)"),
    max_results: int = Query(50, description="Maximum number of events to return"),
    calendar_id: str = Query("primary", description="Calendar ID (default: primary)"),
    current_user: User = Depends(get_current_user)
):
    """
    List calendar events within a time range.
    
    If no time range is specified, returns events for next 7 days.
    """
    try:
        from datetime import datetime
        
        client = get_calendar_client()
        
        # Parse datetime strings
        time_min_dt = datetime.fromisoformat(time_min.replace('Z', '+00:00')) if time_min else None
        time_max_dt = datetime.fromisoformat(time_max.replace('Z', '+00:00')) if time_max else None
        
        events = client.list_events(
            user_id=current_user.id,
            time_min=time_min_dt,
            time_max=time_max_dt,
            max_results=max_results,
            calendar_id=calendar_id
        )
        
        return {
            "success": True,
            "events": events,
            "count": len(events),
            "time_min": time_min,
            "time_max": time_max,
            "user_id": current_user.id
        }
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"Invalid datetime format: {str(e)}")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to list calendar events: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to list events: {str(e)}")


@router.get("/events/search")
async def search_calendar_events(
    query: str = Query(..., description="Search query string"),
    time_min: str = Query(None, description="Start time in ISO format"),
    time_max: str = Query(None, description="End time in ISO format"),
    max_results: int = Query(20, description="Maximum number of results"),
    calendar_id: str = Query("primary", description="Calendar ID (default: primary)"),
    current_user: User = Depends(get_current_user)
):
    """
    Search calendar events by query string.
    
    Searches in event titles, descriptions, and locations.
    """
    try:
        from datetime import datetime
        
        client = get_calendar_client()
        
        # Parse datetime strings
        time_min_dt = datetime.fromisoformat(time_min.replace('Z', '+00:00')) if time_min else None
        time_max_dt = datetime.fromisoformat(time_max.replace('Z', '+00:00')) if time_max else None
        
        events = client.search_events(
            user_id=current_user.id,
            query=query,
            time_min=time_min_dt,
            time_max=time_max_dt,
            max_results=max_results,
            calendar_id=calendar_id
        )
        
        return {
            "success": True,
            "query": query,
            "events": events,
            "count": len(events),
            "user_id": current_user.id
        }
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"Invalid datetime format: {str(e)}")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to search calendar events: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to search events: {str(e)}")


@router.post("/events/quick")
async def quick_add_calendar_event(
    text: str = Query(..., description="Natural language event description"),
    calendar_id: str = Query("primary", description="Calendar ID (default: primary)"),
    current_user: User = Depends(get_current_user)
):
    """
    Quick add an event using natural language text.
    
    Example: "Meeting with John tomorrow at 3pm for 1 hour"
    """
    try:
        client = get_calendar_client()
        
        event = client.quick_add_event(
            user_id=current_user.id,
            text=text,
            calendar_id=calendar_id
        )
        
        logger.info(f"Quick added calendar event for user {current_user.id}: {text[:50]}...")
        
        return {
            "success": True,
            "message": "Event added successfully",
            "event": event,
            "event_id": event.get("id"),
            "text": text,
            "user_id": current_user.id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to quick add calendar event: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to quick add event: {str(e)}")


@router.get("/events/upcoming")
async def get_upcoming_calendar_events(
    days_ahead: int = Query(7, description="Number of days to look ahead"),
    max_results: int = Query(20, description="Maximum number of events"),
    calendar_id: str = Query("primary", description="Calendar ID (default: primary)"),
    current_user: User = Depends(get_current_user)
):
    """
    Get upcoming calendar events.
    """
    try:
        client = get_calendar_client()
        
        events = client.get_upcoming_events(
            user_id=current_user.id,
            days_ahead=days_ahead,
            max_results=max_results,
            calendar_id=calendar_id
        )
        
        return {
            "success": True,
            "events": events,
            "count": len(events),
            "days_ahead": days_ahead,
            "user_id": current_user.id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get upcoming calendar events: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get upcoming events: {str(e)}")


@router.get("/events/today")
async def get_todays_calendar_events(
    calendar_id: str = Query("primary", description="Calendar ID (default: primary)"),
    current_user: User = Depends(get_current_user)
):
    """
    Get today's calendar events.
    """
    try:
        client = get_calendar_client()
        
        events = client.get_todays_events(
            user_id=current_user.id,
            calendar_id=calendar_id
        )
        
        return {
            "success": True,
            "events": events,
            "count": len(events),
            "date": datetime.utcnow().date().isoformat(),
            "user_id": current_user.id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get today's calendar events: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get today's events: {str(e)}")


@router.post("/freebusy")
async def get_free_busy_info(
    time_min: str = Query(..., description="Start time in ISO format"),
    time_max: str = Query(..., description="End time in ISO format"),
    calendar_ids: str = Query(None, description="Comma-separated list of calendar IDs"),
    current_user: User = Depends(get_current_user)
):
    """
    Get free/busy information for calendars.
    
    Returns time slots when calendars are busy.
    """
    try:
        from datetime import datetime
        
        client = get_calendar_client()
        
        # Parse datetime strings
        time_min_dt = datetime.fromisoformat(time_min.replace('Z', '+00:00'))
        time_max_dt = datetime.fromisoformat(time_max.replace('Z', '+00:00'))
        
        # Parse calendar IDs
        calendar_id_list = calendar_ids.split(",") if calendar_ids else None
        
        free_busy = client.get_free_busy(
            user_id=current_user.id,
            time_min=time_min_dt,
            time_max=time_max_dt,
            calendar_ids=calendar_id_list
        )
        
        return {
            "success": True,
            "free_busy": free_busy,
            "time_min": time_min,
            "time_max": time_max,
            "calendar_ids": calendar_id_list,
            "user_id": current_user.id
        }
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"Invalid datetime format: {str(e)}")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get free/busy information: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get free/busy info: {str(e)}")
