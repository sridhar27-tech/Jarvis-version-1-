"""
Google Calendar Integration for JARVIS v2.0

Provides OAuth2 authentication flow and calendar operations:
- OAuth2 authentication with Google
- Token management and refresh
- Calendar access and permissions
- User calendar retrieval
- Integration with JARVIS user system

This module handles the authentication layer for Google Calendar.
Calendar CRUD operations will be in commit 75.
"""

import os
import json
import logging
from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from fastapi import HTTPException

logger = logging.getLogger(__name__)


class GoogleCalendarClient:
    """
    Google Calendar OAuth2 client for JARVIS.
    
    Handles authentication, token storage, and service initialization.
    Supports multiple users with per-user token storage.
    """
    
    # OAuth2 scopes for calendar access
    SCOPES = [
        'https://www.googleapis.com/auth/calendar',  # Full calendar access
        'https://www.googleapis.com/auth/calendar.events',  # Event management
        'https://www.googleapis.com/auth/calendar.readonly',  # Read-only access
    ]
    
    def __init__(self):
        """Initialize Google Calendar client with OAuth2 configuration."""
        self.client_id = os.getenv('GOOGLE_CLIENT_ID')
        self.client_secret = os.getenv('GOOGLE_CLIENT_SECRET')
        self.redirect_uri = os.getenv('GOOGLE_REDIRECT_URI', 'http://localhost:8000/integrations/google/callback')
        
        # Token storage directory
        self.tokens_dir = Path('data/tokens/google')
        self.tokens_dir.mkdir(parents=True, exist_ok=True)
        
        # Validate configuration
        if not self.client_id or not self.client_secret:
            logger.warning("Google Calendar credentials not configured. Set GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET.")
        
        # Active services cache (user_id -> service)
        self._services: Dict[int, Any] = {}
        
        logger.info("Google Calendar client initialized")
    
    def _get_token_path(self, user_id: int) -> Path:
        """Get the token file path for a user."""
        return self.tokens_dir / f"user_{user_id}_calendar_token.json"
    
    def is_configured(self) -> bool:
        """Check if Google Calendar is properly configured."""
        return bool(self.client_id and self.client_secret)
    
    def is_authenticated(self, user_id: int) -> bool:
        """Check if a user has authenticated with Google Calendar."""
        token_path = self._get_token_path(user_id)
        return token_path.exists()
    
    def get_auth_url(self, user_id: int, state: Optional[str] = None) -> str:
        """
        Generate OAuth2 authorization URL for user to authenticate.
        
        Args:
            user_id: User ID to associate with the token
            state: Optional state parameter for CSRF protection
            
        Returns:
            Authorization URL to redirect user to
            
        Raises:
            HTTPException: If client is not configured
        """
        if not self.is_configured():
            raise HTTPException(
                status_code=500,
                detail="Google Calendar integration not configured. Please set GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET."
            )
        
        # Create OAuth2 flow
        flow = Flow.from_client_config(
            {
                "web": {
                    "client_id": self.client_id,
                    "client_secret": self.client_secret,
                    "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                    "token_uri": "https://oauth2.googleapis.com/token",
                    "redirect_uris": [self.redirect_uri],
                }
            },
            scopes=self.SCOPES,
            redirect_uri=self.redirect_uri
        )
        
        # Generate authorization URL
        auth_url, _ = flow.authorization_url(
            access_type='offline',  # Request refresh token
            include_granted_scopes='true',
            prompt='consent',  # Force consent screen to get refresh token
            state=state or str(user_id)
        )
        
        logger.info(f"Generated auth URL for user {user_id}")
        return auth_url
    
    def handle_oauth_callback(self, user_id: int, code: str) -> Dict[str, Any]:
        """
        Handle OAuth2 callback and exchange code for tokens.
        
        Args:
            user_id: User ID to associate with the token
            code: Authorization code from OAuth2 callback
            
        Returns:
            Dict with authentication status and user info
            
        Raises:
            HTTPException: If exchange fails or client not configured
        """
        if not self.is_configured():
            raise HTTPException(
                status_code=500,
                detail="Google Calendar integration not configured"
            )
        
        try:
            # Create OAuth2 flow
            flow = Flow.from_client_config(
                {
                    "web": {
                        "client_id": self.client_id,
                        "client_secret": self.client_secret,
                        "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                        "token_uri": "https://oauth2.googleapis.com/token",
                        "redirect_uris": [self.redirect_uri],
                    }
                },
                scopes=self.SCOPES,
                redirect_uri=self.redirect_uri
            )
            
            # Exchange code for token
            flow.fetch_token(code=code)
            credentials = flow.credentials
            
            # Save token to file
            token_path = self._get_token_path(user_id)
            token_data = {
                'token': credentials.token,
                'refresh_token': credentials.refresh_token,
                'token_uri': credentials.token_uri,
                'client_id': credentials.client_id,
                'client_secret': credentials.client_secret,
                'scopes': credentials.scopes,
                'expiry': credentials.expiry.isoformat() if credentials.expiry else None,
                'user_id': user_id,
                'created_at': datetime.utcnow().isoformat()
            }
            
            with open(token_path, 'w') as f:
                json.dump(token_data, f, indent=2)
            
            logger.info(f"Saved Google Calendar token for user {user_id}")
            
            # Get user calendar info
            service = self._build_service(credentials)
            user_info = self._get_calendar_info(service)
            
            return {
                'authenticated': True,
                'user_id': user_id,
                'calendar_info': user_info,
                'scopes': credentials.scopes
            }
            
        except Exception as e:
            logger.error(f"OAuth callback failed for user {user_id}: {str(e)}")
            raise HTTPException(
                status_code=400,
                detail=f"Failed to authenticate with Google Calendar: {str(e)}"
            )
    
    def _load_credentials(self, user_id: int) -> Optional[Credentials]:
        """
        Load and refresh user credentials from token file.
        
        Args:
            user_id: User ID
            
        Returns:
            Credentials object or None if not authenticated
        """
        token_path = self._get_token_path(user_id)
        
        if not token_path.exists():
            return None
        
        try:
            with open(token_path, 'r') as f:
                token_data = json.load(f)
            
            credentials = Credentials(
                token=token_data['token'],
                refresh_token=token_data.get('refresh_token'),
                token_uri=token_data['token_uri'],
                client_id=token_data['client_id'],
                client_secret=token_data['client_secret'],
                scopes=token_data['scopes']
            )
            
            # Refresh token if expired
            if credentials.expired and credentials.refresh_token:
                logger.info(f"Refreshing expired token for user {user_id}")
                credentials.refresh(Request())
                
                # Save refreshed token
                token_data.update({
                    'token': credentials.token,
                    'expiry': credentials.expiry.isoformat() if credentials.expiry else None,
                    'refreshed_at': datetime.utcnow().isoformat()
                })
                
                with open(token_path, 'w') as f:
                    json.dump(token_data, f, indent=2)
            
            return credentials
            
        except Exception as e:
            logger.error(f"Failed to load credentials for user {user_id}: {str(e)}")
            return None
    
    def _build_service(self, credentials: Credentials):
        """Build Google Calendar API service with credentials."""
        return build('calendar', 'v3', credentials=credentials)
    
    def get_service(self, user_id: int):
        """
        Get or create Google Calendar service for user.
        
        Args:
            user_id: User ID
            
        Returns:
            Google Calendar API service object
            
        Raises:
            HTTPException: If user not authenticated
        """
        # Check cache
        if user_id in self._services:
            return self._services[user_id]
        
        # Load credentials
        credentials = self._load_credentials(user_id)
        if not credentials:
            raise HTTPException(
                status_code=401,
                detail="User not authenticated with Google Calendar. Please authenticate first."
            )
        
        # Build and cache service
        service = self._build_service(credentials)
        self._services[user_id] = service
        
        return service
    
    def _get_calendar_info(self, service) -> Dict[str, Any]:
        """
        Get basic calendar information for authenticated user.
        
        Args:
            service: Google Calendar API service
            
        Returns:
            Dict with calendar info
        """
        try:
            # Get calendar list
            calendar_list = service.calendarList().list().execute()
            calendars = calendar_list.get('items', [])
            
            # Find primary calendar
            primary = next((cal for cal in calendars if cal.get('primary')), None)
            
            return {
                'primary_calendar': primary.get('id') if primary else None,
                'calendar_count': len(calendars),
                'calendars': [
                    {
                        'id': cal['id'],
                        'summary': cal.get('summary', 'Untitled'),
                        'primary': cal.get('primary', False),
                        'access_role': cal.get('accessRole', 'unknown')
                    }
                    for cal in calendars[:5]  # Return first 5
                ]
            }
            
        except HttpError as e:
            logger.error(f"Failed to get calendar info: {str(e)}")
            return {
                'primary_calendar': None,
                'calendar_count': 0,
                'calendars': []
            }
    
    def revoke_access(self, user_id: int) -> bool:
        """
        Revoke Google Calendar access and delete stored token.
        
        Args:
            user_id: User ID
            
        Returns:
            True if successful, False otherwise
        """
        try:
            token_path = self._get_token_path(user_id)
            
            if token_path.exists():
                token_path.unlink()
                logger.info(f"Revoked Google Calendar access for user {user_id}")
            
            # Clear service cache
            if user_id in self._services:
                del self._services[user_id]
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to revoke access for user {user_id}: {str(e)}")
            return False
    
    def get_auth_status(self, user_id: int) -> Dict[str, Any]:
        """
        Get authentication status for user.
        
        Args:
            user_id: User ID
            
        Returns:
            Dict with authentication status and details
        """
        if not self.is_configured():
            return {
                'configured': False,
                'authenticated': False,
                'message': 'Google Calendar integration not configured'
            }
        
        token_path = self._get_token_path(user_id)
        
        if not token_path.exists():
            return {
                'configured': True,
                'authenticated': False,
                'message': 'User not authenticated with Google Calendar'
            }
        
        try:
            credentials = self._load_credentials(user_id)
            
            if not credentials:
                return {
                    'configured': True,
                    'authenticated': False,
                    'message': 'Failed to load credentials'
                }
            
            # Get calendar info
            service = self._build_service(credentials)
            calendar_info = self._get_calendar_info(service)
            
            return {
                'configured': True,
                'authenticated': True,
                'valid': not credentials.expired,
                'expires_at': credentials.expiry.isoformat() if credentials.expiry else None,
                'scopes': credentials.scopes,
                'calendar_info': calendar_info
            }
            
        except Exception as e:
            logger.error(f"Failed to get auth status for user {user_id}: {str(e)}")
            return {
                'configured': True,
                'authenticated': True,
                'valid': False,
                'error': str(e)
            }
    
    # ============================================================
    # CALENDAR EVENT CRUD OPERATIONS (Commit 75)
    # ============================================================
    
    def create_event(self, user_id: int, event_data: Dict[str, Any], 
                    calendar_id: str = 'primary') -> Dict[str, Any]:
        """
        Create a new calendar event.
        
        Args:
            user_id: User ID
            event_data: Event data dictionary with required fields
            calendar_id: Calendar ID (defaults to primary)
            
        Returns:
            Created event details
            
        Raises:
            HTTPException: If user not authenticated or creation fails
        """
        service = self.get_service(user_id)
        
        try:
            event = service.events().insert(
                calendarId=calendar_id,
                body=event_data
            ).execute()
            
            logger.info(f"Created event for user {user_id}: {event.get('id')}")
            return event
            
        except HttpError as e:
            logger.error(f"Failed to create event for user {user_id}: {str(e)}")
            raise HTTPException(
                status_code=400,
                detail=f"Failed to create calendar event: {str(e)}"
            )
    
    def get_event(self, user_id: int, event_id: str, 
                 calendar_id: str = 'primary') -> Dict[str, Any]:
        """
        Get a specific calendar event.
        
        Args:
            user_id: User ID
            event_id: Event ID
            calendar_id: Calendar ID (defaults to primary)
            
        Returns:
            Event details
            
        Raises:
            HTTPException: If user not authenticated or retrieval fails
        """
        service = self.get_service(user_id)
        
        try:
            event = service.events().get(
                calendarId=calendar_id,
                eventId=event_id
            ).execute()
            
            return event
            
        except HttpError as e:
            logger.error(f"Failed to get event for user {user_id}: {str(e)}")
            raise HTTPException(
                status_code=404,
                detail=f"Event not found: {str(e)}"
            )
    
    def update_event(self, user_id: int, event_id: str, 
                    event_data: Dict[str, Any],
                    calendar_id: str = 'primary') -> Dict[str, Any]:
        """
        Update an existing calendar event.
        
        Args:
            user_id: User ID
            event_id: Event ID
            event_data: Updated event data
            calendar_id: Calendar ID (defaults to primary)
            
        Returns:
            Updated event details
            
        Raises:
            HTTPException: If user not authenticated or update fails
        """
        service = self.get_service(user_id)
        
        try:
            event = service.events().update(
                calendarId=calendar_id,
                eventId=event_id,
                body=event_data
            ).execute()
            
            logger.info(f"Updated event for user {user_id}: {event_id}")
            return event
            
        except HttpError as e:
            logger.error(f"Failed to update event for user {user_id}: {str(e)}")
            raise HTTPException(
                status_code=400,
                detail=f"Failed to update calendar event: {str(e)}"
            )
    
    def delete_event(self, user_id: int, event_id: str,
                    calendar_id: str = 'primary') -> bool:
        """
        Delete a calendar event.
        
        Args:
            user_id: User ID
            event_id: Event ID
            calendar_id: Calendar ID (defaults to primary)
            
        Returns:
            True if successful
            
        Raises:
            HTTPException: If user not authenticated or deletion fails
        """
        service = self.get_service(user_id)
        
        try:
            service.events().delete(
                calendarId=calendar_id,
                eventId=event_id
            ).execute()
            
            logger.info(f"Deleted event for user {user_id}: {event_id}")
            return True
            
        except HttpError as e:
            logger.error(f"Failed to delete event for user {user_id}: {str(e)}")
            raise HTTPException(
                status_code=400,
                detail=f"Failed to delete calendar event: {str(e)}"
            )
    
    def list_events(self, user_id: int,
                   time_min: Optional[datetime] = None,
                   time_max: Optional[datetime] = None,
                   max_results: int = 50,
                   calendar_id: str = 'primary',
                   single_events: bool = True,
                   order_by: str = 'startTime') -> List[Dict[str, Any]]:
        """
        List calendar events within a time range.
        
        Args:
            user_id: User ID
            time_min: Start time (defaults to now)
            time_max: End time (defaults to 7 days from now)
            max_results: Maximum number of results
            calendar_id: Calendar ID (defaults to primary)
            single_events: Expand recurring events
            order_by: 'startTime' or 'updated'
            
        Returns:
            List of event dictionaries
            
        Raises:
            HTTPException: If user not authenticated or retrieval fails
        """
        service = self.get_service(user_id)
        
        # Set default time range
        if time_min is None:
            time_min = datetime.utcnow()
        if time_max is None:
            time_max = time_min + timedelta(days=7)
        
        try:
            events_result = service.events().list(
                calendarId=calendar_id,
                timeMin=time_min.isoformat() + 'Z',
                timeMax=time_max.isoformat() + 'Z',
                maxResults=max_results,
                singleEvents=single_events,
                orderBy=order_by
            ).execute()
            
            events = events_result.get('items', [])
            
            # Format events for easier consumption
            formatted_events = []
            for event in events:
                formatted = {
                    'id': event['id'],
                    'summary': event.get('summary', 'No title'),
                    'description': event.get('description'),
                    'location': event.get('location'),
                    'creator': event.get('creator', {}),
                    'organizer': event.get('organizer', {}),
                    'attendees': event.get('attendees', []),
                    'status': event.get('status'),
                    'html_link': event.get('htmlLink'),
                    'created': event.get('created'),
                    'updated': event.get('updated')
                }
                
                # Parse start/end times
                start = event.get('start', {})
                end = event.get('end', {})
                
                if 'dateTime' in start:
                    formatted['start'] = start['dateTime']
                    formatted['start_date_only'] = False
                else:
                    formatted['start'] = start.get('date')
                    formatted['start_date_only'] = True
                    
                if 'dateTime' in end:
                    formatted['end'] = end['dateTime']
                    formatted['end_date_only'] = False
                else:
                    formatted['end'] = end.get('date')
                    formatted['end_date_only'] = True
                
                formatted_events.append(formatted)
            
            return formatted_events
            
        except HttpError as e:
            logger.error(f"Failed to list events for user {user_id}: {str(e)}")
            raise HTTPException(
                status_code=400,
                detail=f"Failed to list calendar events: {str(e)}"
            )
    
    def search_events(self, user_id: int, query: str,
                     time_min: Optional[datetime] = None,
                     time_max: Optional[datetime] = None,
                     max_results: int = 20,
                     calendar_id: str = 'primary') -> List[Dict[str, Any]]:
        """
        Search events by query string.
        
        Args:
            user_id: User ID
            query: Search query string
            time_min: Start time (defaults to 30 days ago)
            time_max: End time (defaults to now)
            max_results: Maximum number of results
            calendar_id: Calendar ID (defaults to primary)
            
        Returns:
            List of matching events
            
        Raises:
            HTTPException: If user not authenticated or search fails
        """
        service = self.get_service(user_id)
        
        # Set default time range
        if time_min is None:
            time_min = datetime.utcnow() - timedelta(days=30)
        if time_max is None:
            time_max = datetime.utcnow()
        
        try:
            events_result = service.events().list(
                calendarId=calendar_id,
                timeMin=time_min.isoformat() + 'Z',
                timeMax=time_max.isoformat() + 'Z',
                q=query,
                maxResults=max_results,
                singleEvents=True,
                orderBy='startTime'
            ).execute()
            
            events = events_result.get('items', [])
            
            # Format events (similar to list_events)
            formatted_events = []
            for event in events:
                formatted = {
                    'id': event['id'],
                    'summary': event.get('summary', 'No title'),
                    'description': event.get('description'),
                    'location': event.get('location'),
                    'creator': event.get('creator', {}),
                    'status': event.get('status'),
                    'html_link': event.get('htmlLink'),
                }
                
                # Parse start/end times
                start = event.get('start', {})
                end = event.get('end', {})
                
                if 'dateTime' in start:
                    formatted['start'] = start['dateTime']
                    formatted['start_date_only'] = False
                else:
                    formatted['start'] = start.get('date')
                    formatted['start_date_only'] = True
                    
                if 'dateTime' in end:
                    formatted['end'] = end['dateTime']
                    formatted['end_date_only'] = False
                else:
                    formatted['end'] = end.get('date')
                    formatted['end_date_only'] = True
                
                formatted_events.append(formatted)
            
            return formatted_events
            
        except HttpError as e:
            logger.error(f"Failed to search events for user {user_id}: {str(e)}")
            raise HTTPException(
                status_code=400,
                detail=f"Failed to search calendar events: {str(e)}"
            )
    
    def quick_add_event(self, user_id: int, text: str,
                       calendar_id: str = 'primary') -> Dict[str, Any]:
        """
        Quick add an event using natural language text.
        
        Example: "Meeting with John tomorrow at 3pm for 1 hour"
        
        Args:
            user_id: User ID
            text: Natural language event description
            calendar_id: Calendar ID (defaults to primary)
            
        Returns:
            Created event details
            
        Raises:
            HTTPException: If user not authenticated or creation fails
        """
        service = self.get_service(user_id)
        
        try:
            event = service.events().quickAdd(
                calendarId=calendar_id,
                text=text
            ).execute()
            
            logger.info(f"Quick added event for user {user_id}: {text[:50]}...")
            return event
            
        except HttpError as e:
            logger.error(f"Failed to quick add event for user {user_id}: {str(e)}")
            raise HTTPException(
                status_code=400,
                detail=f"Failed to quick add calendar event: {str(e)}"
            )
    
    def get_upcoming_events(self, user_id: int,
                           days_ahead: int = 7,
                           max_results: int = 20,
                           calendar_id: str = 'primary') -> List[Dict[str, Any]]:
        """
        Get upcoming events for the specified number of days.
        
        Args:
            user_id: User ID
            days_ahead: Number of days to look ahead
            max_results: Maximum number of results
            calendar_id: Calendar ID (defaults to primary)
            
        Returns:
            List of upcoming events
        """
        time_min = datetime.utcnow()
        time_max = time_min + timedelta(days=days_ahead)
        
        return self.list_events(
            user_id=user_id,
            time_min=time_min,
            time_max=time_max,
            max_results=max_results,
            calendar_id=calendar_id
        )
    
    def get_todays_events(self, user_id: int,
                         calendar_id: str = 'primary') -> List[Dict[str, Any]]:
        """
        Get today's events.
        
        Args:
            user_id: User ID
            calendar_id: Calendar ID (defaults to primary)
            
        Returns:
            List of today's events
        """
        today = datetime.utcnow().date()
        time_min = datetime(today.year, today.month, today.day, 0, 0, 0)
        time_max = datetime(today.year, today.month, today.day, 23, 59, 59)
        
        return self.list_events(
            user_id=user_id,
            time_min=time_min,
            time_max=time_max,
            calendar_id=calendar_id
        )
    
    def get_free_busy(self, user_id: int,
                     time_min: datetime,
                     time_max: datetime,
                     calendar_ids: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        Get free/busy information for calendars.
        
        Args:
            user_id: User ID
            time_min: Start time
            time_max: End time
            calendar_ids: List of calendar IDs (defaults to all)
            
        Returns:
            Free/busy information
            
        Raises:
            HTTPException: If user not authenticated or query fails
        """
        service = self.get_service(user_id)
        
        # Default to primary calendar if none specified
        if not calendar_ids:
            calendar_ids = ['primary']
        
        try:
            body = {
                'timeMin': time_min.isoformat() + 'Z',
                'timeMax': time_max.isoformat() + 'Z',
                'items': [{'id': cal_id} for cal_id in calendar_ids]
            }
            
            free_busy = service.freebusy().query(body=body).execute()
            
            return free_busy.get('calendars', {})
            
        except HttpError as e:
            logger.error(f"Failed to get free/busy info for user {user_id}: {str(e)}")
            raise HTTPException(
                status_code=400,
                detail=f"Failed to get free/busy information: {str(e)}"
            )


# Global client instance
_calendar_client: Optional[GoogleCalendarClient] = None


def get_calendar_client() -> GoogleCalendarClient:
    """Get or create the global Google Calendar client."""
    global _calendar_client
    if _calendar_client is None:
        _calendar_client = GoogleCalendarClient()
    return _calendar_client
