"""
Spotify API Routes for JARVIS v2.0

OAuth2 authentication endpoints and Spotify Web API operations.

Commit 80: Spotify OAuth2 integration
Commit 81: Spotify playback control (play/pause/skip/volume)
Commit 82: Spotify playlist management
"""

from fastapi import APIRouter, HTTPException, Query, Depends
from fastapi.responses import RedirectResponse
from typing import Optional, List
import logging

from ..integrations.spotify_client import get_spotify_client
from ..auth.jwt_handler import get_current_user
from ..database.models import User

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/integrations/spotify", tags=["Spotify"])


# ============================================================
# OAUTH2 AUTHENTICATION ENDPOINTS (Commit 80)
# ============================================================

@router.get("/auth")
async def start_spotify_auth(
    current_user: User = Depends(get_current_user)
):
    """Start Spotify OAuth2 authentication flow."""
    try:
        client = get_spotify_client()
        
        if not client.is_configured():
            raise HTTPException(
                status_code=503,
                detail={
                    "error": "Spotify not configured",
                    "message": "Please configure SPOTIFY_CLIENT_ID and SPOTIFY_CLIENT_SECRET in .env file"
                }
            )
        
        auth_url = client.get_auth_url(current_user.id)
        
        logger.info(f"Started Spotify auth for user {current_user.id}")
        
        return {
            "auth_url": auth_url,
            "message": "Please visit the auth_url to authorize JARVIS to access your Spotify",
            "user_id": current_user.id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to start Spotify auth: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Authentication failed: {str(e)}")


@router.get("/callback")
async def spotify_callback(
    code: str = Query(...),
    state: str = Query(...),
    error: Optional[str] = Query(None)
):
    """Handle OAuth2 callback from Spotify."""
    try:
        if error:
            logger.error(f"Spotify OAuth error: {error}")
            return RedirectResponse(
                url=f"http://localhost:3000/settings/integrations?spotify_error={error}",
                status_code=302
            )
        
        try:
            user_id = int(state)
        except (ValueError, TypeError):
            raise HTTPException(status_code=400, detail="Invalid state parameter")
        
        client = get_spotify_client()
        result = client.handle_oauth_callback(user_id, code)
        
        logger.info(f"Spotify authenticated for user {user_id}")
        
        display_name = result.get('user_info', {}).get('display_name', '')
        return RedirectResponse(
            url=f"http://localhost:3000/settings/integrations?spotify_success=true&user={display_name}",
            status_code=302
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Spotify callback failed: {str(e)}")
        return RedirectResponse(
            url=f"http://localhost:3000/settings/integrations?spotify_error={str(e)}",
            status_code=302
        )


@router.get("/status")
async def get_spotify_status(
    current_user: User = Depends(get_current_user)
):
    """Get Spotify authentication status for current user."""
    try:
        client = get_spotify_client()
        status = client.get_auth_status(current_user.id)
        
        return {
            "user_id": current_user.id,
            "username": current_user.username,
            **status
        }
        
    except Exception as e:
        logger.error(f"Failed to get Spotify status: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Status check failed: {str(e)}")


@router.delete("/revoke")
async def revoke_spotify_access(
    current_user: User = Depends(get_current_user)
):
    """Revoke Spotify access and delete stored tokens."""
    try:
        client = get_spotify_client()
        success = client.revoke_access(current_user.id)
        
        if success:
            logger.info(f"Revoked Spotify access for user {current_user.id}")
            return {
                "success": True,
                "message": "Spotify access revoked successfully",
                "user_id": current_user.id
            }
        else:
            raise HTTPException(status_code=500, detail="Failed to revoke access")
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to revoke Spotify access: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Revocation failed: {str(e)}")


# ============================================================
# PLAYBACK CONTROL ENDPOINTS (Commit 81)
# ============================================================

@router.get("/player")
async def get_playback_state(
    current_user: User = Depends(get_current_user)
):
    """Get current playback state."""
    try:
        client = get_spotify_client()
        state = client.get_playback_state(current_user.id)
        
        return {
            "success": True,
            "playback_state": state,
            "user_id": current_user.id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get playback state: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get playback state: {str(e)}")


@router.get("/player/currently-playing")
async def get_currently_playing(
    current_user: User = Depends(get_current_user)
):
    """Get currently playing track."""
    try:
        client = get_spotify_client()
        track = client.get_currently_playing(current_user.id)
        
        return {
            "success": True,
            "currently_playing": track,
            "user_id": current_user.id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get currently playing: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get currently playing: {str(e)}")


@router.put("/player/play")
async def play(
    context_uri: Optional[str] = Query(None, description="URI of context to play"),
    uris: Optional[str] = Query(None, description="Comma-separated track URIs"),
    position_ms: int = Query(0, description="Position to start from"),
    current_user: User = Depends(get_current_user)
):
    """Start or resume playback."""
    try:
        client = get_spotify_client()
        
        uri_list = uris.split(',') if uris else None
        
        success = client.play(
            user_id=current_user.id,
            context_uri=context_uri,
            uris=uri_list,
            position_ms=position_ms
        )
        
        return {
            "success": success,
            "message": "Playback started",
            "user_id": current_user.id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to start playback: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to start playback: {str(e)}")


@router.put("/player/pause")
async def pause(
    current_user: User = Depends(get_current_user)
):
    """Pause playback."""
    try:
        client = get_spotify_client()
        success = client.pause(current_user.id)
        
        return {
            "success": success,
            "message": "Playback paused",
            "user_id": current_user.id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to pause playback: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to pause playback: {str(e)}")


@router.post("/player/next")
async def skip_next(
    current_user: User = Depends(get_current_user)
):
    """Skip to next track."""
    try:
        client = get_spotify_client()
        success = client.skip_next(current_user.id)
        
        return {
            "success": success,
            "message": "Skipped to next track",
            "user_id": current_user.id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to skip to next: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to skip to next: {str(e)}")


@router.post("/player/previous")
async def skip_previous(
    current_user: User = Depends(get_current_user)
):
    """Skip to previous track."""
    try:
        client = get_spotify_client()
        success = client.skip_previous(current_user.id)
        
        return {
            "success": success,
            "message": "Skipped to previous track",
            "user_id": current_user.id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to skip to previous: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to skip to previous: {str(e)}")


@router.put("/player/volume")
async def set_volume(
    volume: int = Query(..., description="Volume percentage (0-100)"),
    current_user: User = Depends(get_current_user)
):
    """Set playback volume."""
    try:
        client = get_spotify_client()
        success = client.set_volume(current_user.id, volume)
        
        return {
            "success": success,
            "message": f"Volume set to {volume}%",
            "volume": volume,
            "user_id": current_user.id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to set volume: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to set volume: {str(e)}")


@router.put("/player/shuffle")
async def set_shuffle(
    state: bool = Query(..., description="Shuffle state"),
    current_user: User = Depends(get_current_user)
):
    """Set shuffle mode."""
    try:
        client = get_spotify_client()
        success = client.set_shuffle(current_user.id, state)
        
        return {
            "success": success,
            "message": f"Shuffle {'enabled' if state else 'disabled'}",
            "shuffle": state,
            "user_id": current_user.id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to set shuffle: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to set shuffle: {str(e)}")


@router.put("/player/repeat")
async def set_repeat(
    state: str = Query(..., description="Repeat state: track, context, or off"),
    current_user: User = Depends(get_current_user)
):
    """Set repeat mode."""
    try:
        client = get_spotify_client()
        success = client.set_repeat_mode(current_user.id, state)
        
        return {
            "success": success,
            "message": f"Repeat mode set to {state}",
            "repeat": state,
            "user_id": current_user.id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to set repeat: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to set repeat: {str(e)}")


@router.get("/devices")
async def get_devices(
    current_user: User = Depends(get_current_user)
):
    """Get available playback devices."""
    try:
        client = get_spotify_client()
        devices = client.get_devices(current_user.id)
        
        return {
            "success": True,
            "devices": devices,
            "count": len(devices),
            "user_id": current_user.id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get devices: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get devices: {str(e)}")


# ============================================================
# PLAYLIST MANAGEMENT ENDPOINTS (Commit 82)
# ============================================================

@router.get("/playlists")
async def get_playlists(
    limit: int = Query(50, description="Maximum number of playlists"),
    offset: int = Query(0, description="Pagination offset"),
    current_user: User = Depends(get_current_user)
):
    """Get user's playlists."""
    try:
        client = get_spotify_client()
        playlists = client.get_user_playlists(current_user.id, limit, offset)
        
        return {
            "success": True,
            "playlists": playlists,
            "user_id": current_user.id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get playlists: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get playlists: {str(e)}")


@router.get("/playlists/{playlist_id}")
async def get_playlist(
    playlist_id: str,
    current_user: User = Depends(get_current_user)
):
    """Get a specific playlist."""
    try:
        client = get_spotify_client()
        playlist = client.get_playlist(current_user.id, playlist_id)
        
        return {
            "success": True,
            "playlist": playlist,
            "user_id": current_user.id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get playlist: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get playlist: {str(e)}")


@router.post("/playlists")
async def create_playlist(
    name: str = Query(..., description="Playlist name"),
    description: Optional[str] = Query(None, description="Playlist description"),
    public: bool = Query(False, description="Whether playlist is public"),
    current_user: User = Depends(get_current_user)
):
    """Create a new playlist."""
    try:
        client = get_spotify_client()
        playlist = client.create_playlist(
            user_id=current_user.id,
            name=name,
            description=description,
            public=public
        )
        
        return {
            "success": True,
            "message": "Playlist created successfully",
            "playlist": playlist,
            "user_id": current_user.id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to create playlist: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to create playlist: {str(e)}")


@router.put("/playlists/{playlist_id}")
async def update_playlist(
    playlist_id: str,
    name: Optional[str] = Query(None, description="Playlist name"),
    description: Optional[str] = Query(None, description="Playlist description"),
    public: Optional[bool] = Query(None, description="Whether playlist is public"),
    current_user: User = Depends(get_current_user)
):
    """Update playlist details."""
    try:
        client = get_spotify_client()
        success = client.update_playlist(
            user_id=current_user.id,
            playlist_id=playlist_id,
            name=name,
            description=description,
            public=public
        )
        
        return {
            "success": success,
            "message": "Playlist updated successfully",
            "playlist_id": playlist_id,
            "user_id": current_user.id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to update playlist: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to update playlist: {str(e)}")


@router.post("/playlists/{playlist_id}/tracks")
async def add_to_playlist(
    playlist_id: str,
    track_uris: str = Query(..., description="Comma-separated track URIs"),
    position: Optional[int] = Query(None, description="Position to insert tracks"),
    current_user: User = Depends(get_current_user)
):
    """Add tracks to playlist."""
    try:
        client = get_spotify_client()
        uri_list = track_uris.split(',')
        
        result = client.add_to_playlist(
            user_id=current_user.id,
            playlist_id=playlist_id,
            track_uris=uri_list,
            position=position
        )
        
        return {
            "success": True,
            "message": f"Added {len(uri_list)} tracks to playlist",
            "result": result,
            "user_id": current_user.id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to add tracks to playlist: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to add tracks: {str(e)}")


@router.delete("/playlists/{playlist_id}/tracks")
async def remove_from_playlist(
    playlist_id: str,
    track_uris: str = Query(..., description="Comma-separated track URIs"),
    current_user: User = Depends(get_current_user)
):
    """Remove tracks from playlist."""
    try:
        client = get_spotify_client()
        uri_list = track_uris.split(',')
        
        result = client.remove_from_playlist(
            user_id=current_user.id,
            playlist_id=playlist_id,
            track_uris=uri_list
        )
        
        return {
            "success": True,
            "message": f"Removed {len(uri_list)} tracks from playlist",
            "result": result,
            "user_id": current_user.id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to remove tracks from playlist: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to remove tracks: {str(e)}")


@router.get("/search")
async def search(
    query: str = Query(..., description="Search query"),
    types: str = Query("track,album,artist,playlist", description="Comma-separated search types"),
    limit: int = Query(20, description="Maximum number of results"),
    current_user: User = Depends(get_current_user)
):
    """Search for tracks, albums, artists, or playlists."""
    try:
        client = get_spotify_client()
        type_list = types.split(',')
        
        results = client.search(
            user_id=current_user.id,
            query=query,
            search_types=type_list,
            limit=limit
        )
        
        return {
            "success": True,
            "query": query,
            "results": results,
            "user_id": current_user.id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to search: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to search: {str(e)}")


@router.get("/me/recently-played")
async def get_recently_played(
    limit: int = Query(50, description="Maximum number of tracks"),
    current_user: User = Depends(get_current_user)
):
    """Get recently played tracks."""
    try:
        client = get_spotify_client()
        tracks = client.get_recently_played(current_user.id, limit)
        
        return {
            "success": True,
            "recently_played": tracks,
            "user_id": current_user.id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get recently played: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get recently played: {str(e)}")


@router.get("/me/top/{item_type}")
async def get_top_items(
    item_type: str,
    time_range: str = Query("medium_term", description="Time range: short_term, medium_term, long_term"),
    limit: int = Query(20, description="Maximum number of items"),
    current_user: User = Depends(get_current_user)
):
    """Get user's top tracks or artists."""
    try:
        client = get_spotify_client()
        items = client.get_top_items(
            user_id=current_user.id,
            item_type=item_type,
            time_range=time_range,
            limit=limit
        )
        
        return {
            "success": True,
            "top_items": items,
            "item_type": item_type,
            "time_range": time_range,
            "user_id": current_user.id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get top items: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get top items: {str(e)}")