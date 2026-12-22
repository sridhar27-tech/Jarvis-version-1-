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


# Global client instance
_calendar_client: Optional[GoogleCalendarClient] = None


def get_calendar_client() -> GoogleCalendarClient:
    """Get or create the global Google Calendar client."""
    global _calendar_client
    if _calendar_client is None:
        _calendar_client = GoogleCalendarClient()
    return _calendar_client
