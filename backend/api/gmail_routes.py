"""
Gmail API Routes for JARVIS v2.0

OAuth2 authentication endpoints and email operations.

Commit 77: Gmail OAuth2 integration
Commit 78: Email reading and parsing
Commit 79: Email sending via Gmail
"""

from fastapi import APIRouter, HTTPException, Query, Depends
from fastapi.responses import RedirectResponse
from typing import Optional, List
import logging
from datetime import datetime

from ..integrations.gmail_client import get_gmail_client
from ..auth.jwt_handler import get_current_user
from ..database.models import User

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/integrations/gmail", tags=["Gmail"])


# ============================================================
# OAUTH2 AUTHENTICATION ENDPOINTS (Commit 77)
# ============================================================

@router.get("/auth")
async def start_gmail_auth(
    current_user: User = Depends(get_current_user)
):
    """
    Start Gmail OAuth2 authentication flow.
    
    Returns authorization URL to redirect user to Google consent screen.
    """
    try:
        client = get_gmail_client()
        
        if not client.is_configured():
            raise HTTPException(
                status_code=503,
                detail={
                    "error": "Gmail not configured",
                    "message": "Please configure GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET in .env file",
                    "setup_guide": "https://developers.google.com/gmail/api/quickstart/python"
                }
            )
        
        # Generate auth URL with user ID as state
        auth_url = client.get_auth_url(current_user.id, state=str(current_user.id))
        
        logger.info(f"Started Gmail auth for user {current_user.id}")
        
        return {
            "auth_url": auth_url,
            "message": "Please visit the auth_url to authorize JARVIS to access your Gmail",
            "user_id": current_user.id,
            "instructions": [
                "1. Visit the auth_url in your browser",
                "2. Sign in to your Google account",
                "3. Grant Gmail access permissions",
                "4. You will be redirected back to JARVIS"
            ]
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to start Gmail auth: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Authentication failed: {str(e)}")


@router.get("/callback")
async def gmail_callback(
    code: str = Query(..., description="Authorization code from Google"),
    state: str = Query(..., description="User ID passed in state parameter"),
    error: Optional[str] = Query(None, description="Error from OAuth flow")
):
    """
    Handle OAuth2 callback from Google for Gmail.
    
    This endpoint receives the authorization code and exchanges it for tokens.
    """
    try:
        # Check for OAuth errors
        if error:
            logger.error(f"Google OAuth error: {error}")
            return RedirectResponse(
                url=f"http://localhost:3000/settings/integrations?gmail_error={error}",
                status_code=302
            )
        
        # Extract user ID from state
        try:
            user_id = int(state)
        except (ValueError, TypeError):
            raise HTTPException(status_code=400, detail="Invalid state parameter")
        
        # Exchange code for tokens
        client = get_gmail_client()
        result = client.handle_oauth_callback(user_id, code)
        
        logger.info(f"Gmail authenticated for user {user_id}")
        
        # Redirect to frontend settings with success message
        email_address = result.get('gmail_info', {}).get('email_address', '')
        return RedirectResponse(
            url=f"http://localhost:3000/settings/integrations?gmail_success=true&email={email_address}",
            status_code=302
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Gmail callback failed: {str(e)}")
        return RedirectResponse(
            url=f"http://localhost:3000/settings/integrations?gmail_error={str(e)}",
            status_code=302
        )


@router.get("/status")
async def get_gmail_status(
    current_user: User = Depends(get_current_user)
):
    """
    Get Gmail authentication status for current user.
    """
    try:
        client = get_gmail_client()
        status = client.get_auth_status(current_user.id)
        
        return {
            "user_id": current_user.id,
            "username": current_user.username,
            **status
        }
        
    except Exception as e:
        logger.error(f"Failed to get Gmail status: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Status check failed: {str(e)}")


@router.delete("/revoke")
async def revoke_gmail_access(
    current_user: User = Depends(get_current_user)
):
    """
    Revoke Gmail access and delete stored tokens.
    """
    try:
        client = get_gmail_client()
        success = client.revoke_access(current_user.id)
        
        if success:
            logger.info(f"Revoked Gmail access for user {current_user.id}")
            return {
                "success": True,
                "message": "Gmail access revoked successfully",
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
        logger.error(f"Failed to revoke Gmail access: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Revocation failed: {str(e)}")


# ============================================================
# EMAIL READING ENDPOINTS (Commit 78)
# ============================================================

@router.get("/messages")
async def list_gmail_messages(
    max_results: int = Query(50, description="Maximum number of messages"),
    label_ids: Optional[str] = Query(None, description="Comma-separated label IDs"),
    query: Optional[str] = Query(None, description="Search query string"),
    current_user: User = Depends(get_current_user)
):
    """
    List email messages.
    
    Supports filtering by labels and search queries.
    """
    try:
        client = get_gmail_client()
        
        # Parse label IDs
        label_id_list = label_ids.split(",") if label_ids else None
        
        messages = client.list_messages(
            user_id=current_user.id,
            max_results=max_results,
            label_ids=label_id_list,
            query=query
        )
        
        return {
            "success": True,
            "messages": messages,
            "count": len(messages),
            "max_results": max_results,
            "user_id": current_user.id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to list Gmail messages: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to list messages: {str(e)}")


@router.get("/messages/{message_id}")
async def get_gmail_message(
    message_id: str,
    format: str = Query("full", description="Message format: full, metadata, or minimal"),
    current_user: User = Depends(get_current_user)
):
    """
    Get a specific email message by ID.
    """
    try:
        client = get_gmail_client()
        
        message = client.get_message(
            user_id=current_user.id,
            message_id=message_id,
            format=format
        )
        
        return {
            "success": True,
            "message": message,
            "message_id": message_id,
            "user_id": current_user.id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get Gmail message: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get message: {str(e)}")


@router.get("/messages/search")
async def search_gmail_messages(
    query: str = Query(..., description="Search query string"),
    max_results: int = Query(50, description="Maximum number of results"),
    current_user: User = Depends(get_current_user)
):
    """
    Search email messages by query.
    
    Example queries:
    - from:john@example.com
    - subject:meeting
    - is:unread
    - label:important
    - after:2024/01/01 before:2024/01/31
    """
    try:
        client = get_gmail_client()
        
        messages = client.search_messages(
            user_id=current_user.id,
            query=query,
            max_results=max_results
        )
        
        return {
            "success": True,
            "query": query,
            "messages": messages,
            "count": len(messages),
            "user_id": current_user.id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to search Gmail messages: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to search messages: {str(e)}")


@router.get("/labels")
async def get_gmail_labels(
    current_user: User = Depends(get_current_user)
):
    """
    Get all Gmail labels for user.
    """
    try:
        client = get_gmail_client()
        
        labels = client.get_labels(current_user.id)
        
        return {
            "success": True,
            "labels": labels,
            "count": len(labels),
            "user_id": current_user.id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get Gmail labels: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get labels: {str(e)}")


@router.get("/unread")
async def get_unread_count(
    current_user: User = Depends(get_current_user)
):
    """
    Get count of unread emails.
    """
    try:
        client = get_gmail_client()
        
        count = client.get_unread_count(current_user.id)
        
        return {
            "success": True,
            "unread_count": count,
            "user_id": current_user.id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get unread count: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get unread count: {str(e)}")


# ============================================================
# EMAIL SENDING ENDPOINTS (Commit 79)
# ============================================================

@router.post("/send")
async def send_gmail_message(
    to: str = Query(..., description="Recipient email address(es)"),
    subject: str = Query(..., description="Email subject"),
    body: str = Query(..., description="Email body content"),
    body_type: str = Query("plain", description="Body type: plain or html"),
    cc: Optional[str] = Query(None, description="CC recipient(s)"),
    bcc: Optional[str] = Query(None, description="BCC recipient(s)"),
    current_user: User = Depends(get_current_user)
):
    """
    Send an email message via Gmail.
    """
    try:
        client = get_gmail_client()
        
        result = client.send_message(
            user_id=current_user.id,
            to=to,
            subject=subject,
            body=body,
            body_type=body_type,
            cc=cc,
            bcc=bcc
        )
        
        logger.info(f"Sent email for user {current_user.id}: {subject}")
        
        return {
            "success": True,
            "message": "Email sent successfully",
            "result": result,
            "user_id": current_user.id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to send email: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to send email: {str(e)}")


@router.post("/reply/{message_id}")
async def reply_to_gmail_message(
    message_id: str,
    body: str = Query(..., description="Reply body content"),
    body_type: str = Query("plain", description="Body type: plain or html"),
    current_user: User = Depends(get_current_user)
):
    """
    Reply to an email message.
    """
    try:
        client = get_gmail_client()
        
        result = client.reply_to_message(
            user_id=current_user.id,
            message_id=message_id,
            reply_body=body,
            body_type=body_type
        )
        
        logger.info(f"Sent reply for user {current_user.id} to message {message_id}")
        
        return {
            "success": True,
            "message": "Reply sent successfully",
            "result": result,
            "user_id": current_user.id,
            "original_message_id": message_id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to reply to email: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to reply to email: {str(e)}")


@router.get("/info")
async def get_gmail_info(
    current_user: User = Depends(get_current_user)
):
    """
    Get information about Gmail integration.
    """
    client = get_gmail_client()
    is_authenticated = client.is_authenticated(current_user.id)
    
    return {
        "integration": "Gmail",
        "version": "v1",
        "configured": client.is_configured(),
        "authenticated": is_authenticated,
        "user_id": current_user.id,
        "features": [
            "OAuth2 authentication with Google",
            "Secure token storage and auto-refresh",
            "Email reading with full message parsing",
            "Email sending with HTML support",
            "Reply functionality with proper threading",
            "Label management",
            "Search capabilities with Gmail query syntax",
            "Unread message tracking"
        ],
        "setup_instructions": {
            "1": "Go to Google Cloud Console: https://console.cloud.google.com/",
            "2": "Create a new project or select existing",
            "3": "Enable Gmail API",
            "4": "Create OAuth 2.0 credentials (Web application)",
            "5": "Add authorized redirect URI: http://localhost:8000/integrations/google/callback",
            "6": "Copy Client ID and Client Secret to .env file",
            "7": "Restart JARVIS backend",
            "8": "Call /integrations/gmail/auth to authenticate"
        },
        "required_env_vars": {
            "GOOGLE_CLIENT_ID": "Your OAuth2 Client ID",
            "GOOGLE_CLIENT_SECRET": "Your OAuth2 Client Secret",
            "GOOGLE_REDIRECT_URI": "http://localhost:8000/integrations/google/callback (optional)"
        },
        "api_endpoints": {
            "auth": "GET /integrations/gmail/auth - Start OAuth flow",
            "callback": "GET /integrations/google/callback - OAuth callback handler",
            "status": "GET /integrations/gmail/status - Check auth status",
            "revoke": "DELETE /integrations/gmail/revoke - Revoke access",
            "list_messages": "GET /integrations/gmail/messages - List emails",
            "get_message": "GET /integrations/gmail/messages/{id} - Get specific email",
            "search_messages": "GET /integrations/gmail/messages/search - Search emails",
            "get_labels": "GET /integrations/gmail/labels - Get labels",
            "get_unread": "GET /integrations/gmail/unread - Get unread count",
            "send": "POST /integrations/gmail/send - Send email",
            "reply": "POST /integrations/gmail/reply/{id} - Reply to email",
            "info": "GET /integrations/gmail/info - Integration info"
        },
        "gmail_query_examples": {
            "from": "from:john@example.com",
            "subject": "subject:meeting",
            "unread": "is:unread",
            "starred": "is:starred",
            "important": "label:important",
            "date_range": "after:2024/01/01 before:2024/01/31",
            "has_attachment": "has:attachment",
            "older_than": "older_than:7d"
        }
    }