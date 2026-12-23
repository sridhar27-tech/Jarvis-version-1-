"""
Spotify Integration for JARVIS v2.0

Provides OAuth2 authentication flow and Spotify Web API operations:
- OAuth2 authentication with Spotify
- Token management and refresh
- Playback control (play/pause/skip/volume)
- Playlist management
- Track/album/artist search
- Currently playing information
- Queue management
- Integration with JARVIS user system
"""

import os
import json
import logging
import base64
from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta
from pathlib import Path

import requests
from fastapi import HTTPException

logger = logging.getLogger(__name__)


class SpotifyClient:
    """
    Spotify OAuth2 client for JARVIS.
    
    Handles authentication, token storage, and Spotify Web API operations.
    Supports multiple users with per-user token storage.
    """
    
    # OAuth2 endpoints
    AUTH_URL = "https://accounts.spotify.com/authorize"
    TOKEN_URL = "https://accounts.spotify.com/api/token"
    API_BASE_URL = "https://api.spotify.com/v1"
    
    # OAuth2 scopes for Spotify access
    SCOPES = [
        'user-read-private',           # Read access to user's private information
        'user-read-email',             # Read access to user's email address
        'user-read-playback-state',    # Read access to user's playback state
        'user-modify-playback-state',  # Write access to user's playback state
        'user-read-currently-playing', # Read access to user's currently playing
        'user-read-recently-played',   # Read access to user's recently played tracks
        'playlist-read-private',       # Read access to user's private playlists
        'playlist-read-collaborative', # Read access to collaborative playlists
        'playlist-modify-private',     # Write access to user's private playlists
        'playlist-modify-public',      # Write access to user's public playlists
        'user-library-read',           # Read access to user's library
        'user-library-modify',         # Write access to user's library
        'user-top-read',               # Read access to user's top artists and tracks
        'user-follow-read',            # Read access to user's followed artists
        'user-follow-modify',          # Write access to user's followed artists
    ]
    
    def __init__(self):
        """Initialize Spotify client with OAuth2 configuration."""
        self.client_id = os.getenv('SPOTIFY_CLIENT_ID')
        self.client_secret = os.getenv('SPOTIFY_CLIENT_SECRET')
        self.redirect_uri = os.getenv('SPOTIFY_REDIRECT_URI', 'http://localhost:8000/integrations/spotify/callback')
        
        # Token storage directory
        self.tokens_dir = Path('data/tokens/spotify')
        self.tokens_dir.mkdir(parents=True, exist_ok=True)
        
        # Validate configuration
        if not self.client_id or not self.client_secret:
            logger.warning("Spotify credentials not configured. Set SPOTIFY_CLIENT_ID and SPOTIFY_CLIENT_SECRET.")
        
        # Active access tokens cache (user_id -> token_data)
        self._tokens: Dict[int, Dict[str, Any]] = {}
        
        logger.info("Spotify client initialized")
    
    def _get_token_path(self, user_id: int) -> Path:
        """Get the token file path for a user."""
        return self.tokens_dir / f"user_{user_id}_spotify_token.json"
    
    def is_configured(self) -> bool:
        """Check if Spotify is properly configured."""
        return bool(self.client_id and self.client_secret)
    
    def is_authenticated(self, user_id: int) -> bool:
        """Check if a user has authenticated with Spotify."""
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
                detail="Spotify integration not configured. Please set SPOTIFY_CLIENT_ID and SPOTIFY_CLIENT_SECRET."
            )
        
        # Build authorization URL
        params = {
            'client_id': self.client_id,
            'response_type': 'code',
            'redirect_uri': self.redirect_uri,
            'scope': ' '.join(self.SCOPES),
            'state': state or str(user_id),
            'show_dialog': 'true'  # Force login dialog even if previously authorized
        }
        
        auth_url = f"{self.AUTH_URL}?{self._build_query_string(params)}"
        
        logger.info(f"Generated Spotify auth URL for user {user_id}")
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
                detail="Spotify integration not configured"
            )
        
        try:
            # Prepare token request
            auth_header = base64.b64encode(
                f"{self.client_id}:{self.client_secret}".encode()
            ).decode()
            
            data = {
                'grant_type': 'authorization_code',
                'code': code,
                'redirect_uri': self.redirect_uri,
            }
            
            headers = {
                'Authorization': f'Basic {auth_header}',
                'Content-Type': 'application/x-www-form-urlencoded',
            }
            
            # Exchange code for tokens
            response = requests.post(self.TOKEN_URL, data=data, headers=headers)
            response.raise_for_status()
            
            token_data = response.json()
            
            # Add user ID and timestamp
            token_data['user_id'] = user_id
            token_data['created_at'] = datetime.utcnow().isoformat()
            token_data['refresh_token'] = token_data.get('refresh_token')  # Store refresh token
            
            # Save token to file
            token_path = self._get_token_path(user_id)
            with open(token_path, 'w') as f:
                json.dump(token_data, f, indent=2)
            
            logger.info(f"Saved Spotify token for user {user_id}")
            
            # Get user profile info
            user_info = self._get_user_profile(token_data['access_token'])
            
            return {
                'authenticated': True,
                'user_id': user_id,
                'user_info': user_info,
                'scopes': token_data.get('scope', '').split(' ')
            }
            
        except requests.RequestException as e:
            logger.error(f"OAuth callback failed for user {user_id}: {str(e)}")
            raise HTTPException(
                status_code=400,
                detail=f"Failed to authenticate with Spotify: {str(e)}"
            )
    
    def _load_token_data(self, user_id: int) -> Optional[Dict[str, Any]]:
        """
        Load and refresh user token data from storage.
        
        Args:
            user_id: User ID
            
        Returns:
            Token data dictionary or None if not authenticated
        """
        token_path = self._get_token_path(user_id)
        
        if not token_path.exists():
            return None
        
        try:
            with open(token_path, 'r') as f:
                token_data = json.load(f)
            
            # Check if token is expired
            expires_at = datetime.fromisoformat(token_data.get('expires_at', ''))
            if datetime.utcnow() >= expires_at:
                # Refresh token
                logger.info(f"Refreshing expired token for user {user_id}")
                token_data = self._refresh_token(token_data)
                
                # Save refreshed token
                with open(token_path, 'w') as f:
                    json.dump(token_data, f, indent=2)
            
            return token_data
            
        except Exception as e:
            logger.error(f"Failed to load token for user {user_id}: {str(e)}")
            return None
    
    def _refresh_token(self, token_data: Dict[str, Any]) -> Dict[str, Any]:
        """Refresh Spotify access token using refresh token."""
        try:
            auth_header = base64.b64encode(
                f"{self.client_id}:{self.client_secret}".encode()
            ).decode()
            
            data = {
                'grant_type': 'refresh_token',
                'refresh_token': token_data['refresh_token'],
            }
            
            headers = {
                'Authorization': f'Basic {auth_header}',
                'Content-Type': 'application/x-www-form-urlencoded',
            }
            
            response = requests.post(self.TOKEN_URL, data=data, headers=headers)
            response.raise_for_status()
            
            new_token_data = response.json()
            
            # Merge with existing data (preserve refresh token if not provided)
            if 'refresh_token' not in new_token_data:
                new_token_data['refresh_token'] = token_data['refresh_token']
            
            # Add metadata
            new_token_data['user_id'] = token_data['user_id']
            new_token_data['created_at'] = datetime.utcnow().isoformat()
            new_token_data['refreshed_at'] = datetime.utcnow().isoformat()
            
            # Calculate expiration time
            expires_in = new_token_data.get('expires_in', 3600)
            new_token_data['expires_at'] = (
                datetime.utcnow() + timedelta(seconds=expires_in)
            ).isoformat()
            
            return new_token_data
            
        except Exception as e:
            logger.error(f"Failed to refresh token: {str(e)}")
            raise HTTPException(
                status_code=400,
                detail=f"Failed to refresh Spotify token: {str(e)}"
            )
    
    def _get_user_profile(self, access_token: str) -> Dict[str, Any]:
        """Get Spotify user profile information."""
        try:
            headers = {'Authorization': f'Bearer {access_token}'}
            response = requests.get(f"{self.API_BASE_URL}/me", headers=headers)
            response.raise_for_status()
            
            return response.json()
            
        except Exception as e:
            logger.error(f"Failed to get user profile: {str(e)}")
            return {
                'id': None,
                'display_name': None,
                'email': None,
                'country': None,
                'product': None
            }
    
    def revoke_access(self, user_id: int) -> bool:
        """
        Revoke Spotify access and delete stored token.
        
        Args:
            user_id: User ID
            
        Returns:
            True if successful, False otherwise
        """
        try:
            token_path = self._get_token_path(user_id)
            
            if token_path.exists():
                token_path.unlink()
                logger.info(f"Revoked Spotify access for user {user_id}")
            
            # Clear token cache
            if user_id in self._tokens:
                del self._tokens[user_id]
            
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
                'message': 'Spotify integration not configured'
            }
        
        token_path = self._get_token_path(user_id)
        
        if not token_path.exists():
            return {
                'configured': True,
                'authenticated': False,
                'message': 'User not authenticated with Spotify'
            }
        
        try:
            token_data = self._load_token_data(user_id)
            
            if not token_data:
                return {
                    'configured': True,
                    'authenticated': False,
                    'message': 'Failed to load token'
                }
            
            # Get user info
            user_info = self._get_user_profile(token_data['access_token'])
            
            # Check expiration
            expires_at = datetime.fromisoformat(token_data.get('expires_at', ''))
            is_valid = datetime.utcnow() < expires_at
            
            return {
                'configured': True,
                'authenticated': True,
                'valid': is_valid,
                'expires_at': expires_at.isoformat(),
                'scopes': token_data.get('scope', '').split(' '),
                'user_info': user_info
            }
            
        except Exception as e:
            logger.error(f"Failed to get auth status for user {user_id}: {str(e)}")
            return {
                'configured': True,
                'authenticated': True,
                'valid': False,
                'error': str(e)
            }
    
    def _make_request(self, user_id: int, method: str, endpoint: str,
                     data: Optional[Dict] = None, params: Optional[Dict] = None) -> Any:
        """
        Make authenticated request to Spotify API.
        
        Args:
            user_id: User ID
            method: HTTP method (GET, POST, PUT, DELETE)
            endpoint: API endpoint
            data: Request body data
            params: Query parameters
            
        Returns:
            API response data
            
        Raises:
            HTTPException: If user not authenticated or request fails
        """
        # Load token
        token_data = self._load_token_data(user_id)
        if not token_data:
            raise HTTPException(
                status_code=401,
                detail="User not authenticated with Spotify. Please authenticate first."
            )
        
        # Prepare request
        url = f"{self.API_BASE_URL}{endpoint}"
        headers = {
            'Authorization': f'Bearer {token_data["access_token"]}',
            'Content-Type': 'application/json',
        }
        
        try:
            response = requests.request(
                method=method,
                url=url,
                headers=headers,
                json=data,
                params=params
            )
            
            response.raise_for_status()
            
            # Return JSON response for non-204 responses
            if response.status_code != 204:
                return response.json()
            return {}
            
        except requests.RequestException as e:
            logger.error(f"Spotify API request failed: {str(e)}")
            
            # Try to extract error details
            try:
                error_data = response.json()
                error_msg = error_data.get('error', {}).get('message', str(e))
            except:
                error_msg = str(e)
            
            raise HTTPException(
                status_code=response.status_code if response else 500,
                detail=f"Spotify API error: {error_msg}"
            )
    
    def _build_query_string(self, params: Dict[str, str]) -> str:
        """Build URL query string from parameters."""
        return '&'.join([f"{key}={value}" for key, value in params.items()])
    
    # ============================================================
    # PLAYBACK CONTROL OPERATIONS (Commit 81)
    # ============================================================
    
    def get_playback_state(self, user_id: int) -> Dict[str, Any]:
        """
        Get current playback state.
        
        Args:
            user_id: User ID
            
        Returns:
            Current playback information
            
        Raises:
            HTTPException: If user not authenticated or request fails
        """
        return self._make_request(user_id, 'GET', '/me/player')
    
    def get_currently_playing(self, user_id: int) -> Dict[str, Any]:
        """
        Get currently playing track.
        
        Args:
            user_id: User ID
            
        Returns:
            Currently playing track information
            
        Raises:
            HTTPException: If user not authenticated or request fails
        """
        return self._make_request(user_id, 'GET', '/me/player/currently-playing')
    
    def play(self, user_id: int,
             context_uri: Optional[str] = None,
             uris: Optional[List[str]] = None,
             offset: Optional[Dict] = None,
             position_ms: int = 0) -> bool:
        """
        Start or resume playback.
        
        Args:
            user_id: User ID
            context_uri: URI of context to play (album, playlist, artist)
            uris: List of track URIs to play
            offset: Offset information
            position_ms: Position to start playback from
            
        Returns:
            True if successful
            
        Raises:
            HTTPException: If user not authenticated or request fails
        """
        data = {}
        
        if context_uri:
            data['context_uri'] = context_uri
        
        if uris:
            data['uris'] = uris
        
        if offset:
            data['offset'] = offset
        
        if position_ms > 0:
            data['position_ms'] = position_ms
        
        self._make_request(user_id, 'PUT', '/me/player/play', data=data)
        return True
    
    def pause(self, user_id: int) -> bool:
        """
        Pause playback.
        
        Args:
            user_id: User ID
            
        Returns:
            True if successful
            
        Raises:
            HTTPException: If user not authenticated or request fails
        """
        self._make_request(user_id, 'PUT', '/me/player/pause')
        return True
    
    def skip_next(self, user_id: int) -> bool:
        """
        Skip to next track.
        
        Args:
            user_id: User ID
            
        Returns:
            True if successful
            
        Raises:
            HTTPException: If user not authenticated or request fails
        """
        self._make_request(user_id, 'POST', '/me/player/next')
        return True
    
    def skip_previous(self, user_id: int) -> bool:
        """
        Skip to previous track.
        
        Args:
            user_id: User ID
            
        Returns:
            True if successful
            
        Raises:
            HTTPException: If user not authenticated or request fails
        """
        self._make_request(user_id, 'POST', '/me/player/previous')
        return True
    
    def set_volume(self, user_id: int, volume_percent: int) -> bool:
        """
        Set playback volume.
        
        Args:
            user_id: User ID
            volume_percent: Volume percentage (0-100)
            
        Returns:
            True if successful
            
        Raises:
            HTTPException: If user not authenticated or request fails
        """
        if volume_percent < 0 or volume_percent > 100:
            raise HTTPException(
                status_code=400,
                detail="Volume must be between 0 and 100"
            )
        
        params = {'volume_percent': volume_percent}
        self._make_request(user_id, 'PUT', '/me/player/volume', params=params)
        return True
    
    def get_volume(self, user_id: int) -> int:
        """
        Get current volume level.
        
        Args:
            user_id: User ID
            
        Returns:
            Current volume percentage (0-100)
            
        Raises:
            HTTPException: If user not authenticated or request fails
        """
        playback_state = self.get_playback_state(user_id)
        return playback_state.get('device', {}).get('volume_percent', 50)
    
    def seek(self, user_id: int, position_ms: int) -> bool:
        """
        Seek to position in currently playing track.
        
        Args:
            user_id: User ID
            position_ms: Position in milliseconds
            
        Returns:
            True if successful
            
        Raises:
            HTTPException: If user not authenticated or request fails
        """
        if position_ms < 0:
            raise HTTPException(
                status_code=400,
                detail="Position must be non-negative"
            )
        
        params = {'position_ms': position_ms}
        self._make_request(user_id, 'PUT', '/me/player/seek', params=params)
        return True
    
    def set_repeat_mode(self, user_id: int, state: str) -> bool:
        """
        Set repeat mode.
        
        Args:
            user_id: User ID
            state: 'track', 'context', or 'off'
            
        Returns:
            True if successful
            
        Raises:
            HTTPException: If user not authenticated or request fails
        """
        valid_states = ['track', 'context', 'off']
        if state not in valid_states:
            raise HTTPException(
                status_code=400,
                detail=f"Repeat state must be one of: {', '.join(valid_states)}"
            )
        
        params = {'state': state}
        self._make_request(user_id, 'PUT', '/me/player/repeat', params=params)
        return True
    
    def set_shuffle(self, user_id: int, state: bool) -> bool:
        """
        Set shuffle mode.
        
        Args:
            user_id: User ID
            state: True for shuffle on, False for shuffle off
            
        Returns:
            True if successful
            
        Raises:
            HTTPException: If user not authenticated or request fails
        """
        params = {'state': 'true' if state else 'false'}
        self._make_request(user_id, 'PUT', '/me/player/shuffle', params=params)
        return True
    
    def get_devices(self, user_id: int) -> List[Dict[str, Any]]:
        """
        Get available playback devices.
        
        Args:
            user_id: User ID
            
        Returns:
            List of available devices
            
        Raises:
            HTTPException: If user not authenticated or request fails
        """
        response = self._make_request(user_id, 'GET', '/me/player/devices')
        return response.get('devices', [])
    
    def transfer_playback(self, user_id: int, device_id: str,
                         play: bool = False) -> bool:
        """
        Transfer playback to another device.
        
        Args:
            user_id: User ID
            device_id: Target device ID
            play: Whether to start playing on the new device
            
        Returns:
            True if successful
            
        Raises:
            HTTPException: If user not authenticated or request fails
        """
        data = {
            'device_ids': [device_id],
            'play': play
        }
        
        self._make_request(user_id, 'PUT', '/me/player', data=data)
        return True
    
    # ============================================================
    # PLAYLIST MANAGEMENT OPERATIONS (Commit 82)
    # ============================================================
    
    def get_user_playlists(self, user_id: int,
                          limit: int = 50,
                          offset: int = 0) -> Dict[str, Any]:
        """
        Get user's playlists.
        
        Args:
            user_id: User ID
            limit: Maximum number of playlists to return
            offset: Pagination offset
            
        Returns:
            Playlists information
            
        Raises:
            HTTPException: If user not authenticated or request fails
        """
        params = {'limit': limit, 'offset': offset}
        return self._make_request(user_id, 'GET', '/me/playlists', params=params)
    
    def get_playlist(self, user_id: int, playlist_id: str) -> Dict[str, Any]:
        """
        Get a specific playlist.
        
        Args:
            user_id: User ID
            playlist_id: Playlist ID
            
        Returns:
            Playlist details
            
        Raises:
            HTTPException: If user not authenticated or request fails
        """
        return self._make_request(user_id, 'GET', f'/playlists/{playlist_id}')
    
    def create_playlist(self, user_id: int,
                       name: str,
                       description: Optional[str] = None,
                       public: bool = False,
                       collaborative: bool = False) -> Dict[str, Any]:
        """
        Create a new playlist.
        
        Args:
            user_id: User ID
            name: Playlist name
            description: Playlist description
            public: Whether playlist is public
            collaborative: Whether playlist is collaborative
            
        Returns:
            Created playlist details
            
        Raises:
            HTTPException: If user not authenticated or request fails
        """
        # Get user ID for playlist creation
        user_info = self._get_user_profile(self._load_token_data(user_id)['access_token'])
        user_spotify_id = user_info['id']
        
        data = {
            'name': name,
            'public': public,
            'collaborative': collaborative
        }
        
        if description:
            data['description'] = description
        
        return self._make_request(
            user_id, 'POST', f'/users/{user_spotify_id}/playlists', data=data
        )
    
    def update_playlist(self, user_id: int, playlist_id: str,
                       name: Optional[str] = None,
                       description: Optional[str] = None,
                       public: Optional[bool] = None) -> bool:
        """
        Update playlist details.
        
        Args:
            user_id: User ID
            playlist_id: Playlist ID
            name: New playlist name
            description: New playlist description
            public: New public status
            
        Returns:
            True if successful
            
        Raises:
            HTTPException: If user not authenticated or request fails
        """
        data = {}
        
        if name is not None:
            data['name'] = name
        
        if description is not None:
            data['description'] = description
        
        if public is not None:
            data['public'] = public
        
        self._make_request(user_id, 'PUT', f'/playlists/{playlist_id}', data=data)
        return True
    
    def add_to_playlist(self, user_id: int, playlist_id: str,
                       track_uris: List[str],
                       position: Optional[int] = None) -> Dict[str, Any]:
        """
        Add tracks to playlist.
        
        Args:
            user_id: User ID
            playlist_id: Playlist ID
            track_uris: List of track URIs to add
            position: Position to insert tracks
            
        Returns:
            Operation result
            
        Raises:
            HTTPException: If user not authenticated or request fails
        """
        data = {'uris': track_uris}
        
        if position is not None:
            data['position'] = position
        
        return self._make_request(
            user_id, 'POST', f'/playlists/{playlist_id}/tracks', data=data
        )
    
    def remove_from_playlist(self, user_id: int, playlist_id: str,
                            track_uris: List[str]) -> Dict[str, Any]:
        """
        Remove tracks from playlist.
        
        Args:
            user_id: User ID
            playlist_id: Playlist ID
            track_uris: List of track URIs to remove
            
        Returns:
            Operation result
            
        Raises:
            HTTPException: If user not authenticated or request fails
        """
        data = {
            'tracks': [{'uri': uri} for uri in track_uris]
        }
        
        return self._make_request(
            user_id, 'DELETE', f'/playlists/{playlist_id}/tracks', data=data
        )
    
    def search(self, user_id: int, query: str,
              search_types: List[str] = None,
              limit: int = 20,
              offset: int = 0) -> Dict[str, Any]:
        """
        Search for tracks, albums, artists, or playlists.
        
        Args:
            user_id: User ID
            query: Search query
            search_types: List of types to search (track, album, artist, playlist)
            limit: Maximum number of results
            offset: Pagination offset
            
        Returns:
            Search results
            
        Raises:
            HTTPException: If user not authenticated or request fails
        """
        if search_types is None:
            search_types = ['track', 'album', 'artist', 'playlist']
        
        params = {
            'q': query,
            'type': ','.join(search_types),
            'limit': limit,
            'offset': offset
        }
        
        return self._make_request(user_id, 'GET', '/search', params=params)
    
    def get_recently_played(self, user_id: int,
                           limit: int = 50,
                           before: Optional[int] = None,
                           after: Optional[int] = None) -> Dict[str, Any]:
        """
        Get recently played tracks.
        
        Args:
            user_id: User ID
            limit: Maximum number of tracks
            before: Unix timestamp (milliseconds) - get tracks before this time
            after: Unix timestamp (milliseconds) - get tracks after this time
            
        Returns:
            Recently played tracks
            
        Raises:
            HTTPException: If user not authenticated or request fails
        """
        params = {'limit': limit}
        
        if before:
            params['before'] = before
        if after:
            params['after'] = after
        
        return self._make_request(user_id, 'GET', '/me/player/recently-played', params=params)
    
    def get_top_items(self, user_id: int,
                     item_type: str = 'tracks',
                     time_range: str = 'medium_term',
                     limit: int = 20,
                     offset: int = 0) -> Dict[str, Any]:
        """
        Get user's top tracks or artists.
        
        Args:
            user_id: User ID
            item_type: 'tracks' or 'artists'
            time_range: 'short_term' (4 weeks), 'medium_term' (6 months), 'long_term' (years)
            limit: Maximum number of items
            offset: Pagination offset
            
        Returns:
            Top items
            
        Raises:
            HTTPException: If user not authenticated or request fails
        """
        valid_types = ['tracks', 'artists']
        valid_ranges = ['short_term', 'medium_term', 'long_term']
        
        if item_type not in valid_types:
            raise HTTPException(
                status_code=400,
                detail=f"Item type must be one of: {', '.join(valid_types)}"
            )
        
        if time_range not in valid_ranges:
            raise HTTPException(
                status_code=400,
                detail=f"Time range must be one of: {', '.join(valid_ranges)}"
            )
        
        params = {
            'time_range': time_range,
            'limit': limit,
            'offset': offset
        }
        
        return self._make_request(user_id, 'GET', f'/me/top/{item_type}', params=params)


# Global client instance
_spotify_client: Optional[SpotifyClient] = None


def get_spotify_client() -> SpotifyClient:
    """Get or create the global Spotify client."""
    global _spotify_client
    if _spotify_client is None:
        _spotify_client = SpotifyClient()
    return _spotify_client