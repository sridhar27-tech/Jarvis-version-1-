"""
Gmail Integration for JARVIS v2.0

Provides OAuth2 authentication flow and Gmail API operations:
- OAuth2 authentication with Google
- Token management and refresh
- Email reading and parsing
- Email sending capabilities
- Label and thread management
- Attachment handling
- Integration with JARVIS user system
"""

import os
import json
import logging
import base64
import quopri
from typing import Optional, Dict, Any, List, Tuple
from datetime import datetime
from pathlib import Path
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
import mimetypes

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from fastapi import HTTPException

logger = logging.getLogger(__name__)


class GmailClient:
    """
    Gmail OAuth2 client for JARVIS.
    
    Handles authentication, token storage, and Gmail API operations.
    Supports multiple users with per-user token storage.
    """
    
    # OAuth2 scopes for Gmail access
    SCOPES = [
        'https://www.googleapis.com/auth/gmail.readonly',  # Read-only access
        'https://www.googleapis.com/auth/gmail.send',      # Send emails
        'https://www.googleapis.com/auth/gmail.compose',    # Compose and send
        'https://www.googleapis.com/auth/gmail.modify',     # Modify threads and labels
    ]
    
    def __init__(self):
        """Initialize Gmail client with OAuth2 configuration."""
        self.client_id = os.getenv('GOOGLE_CLIENT_ID')
        self.client_secret = os.getenv('GOOGLE_CLIENT_SECRET')
        self.redirect_uri = os.getenv('GOOGLE_REDIRECT_URI', 'http://localhost:8000/integrations/google/callback')
        
        # Token storage directory
        self.tokens_dir = Path('data/tokens/gmail')
        self.tokens_dir.mkdir(parents=True, exist_ok=True)
        
        # Validate configuration
        if not self.client_id or not self.client_secret:
            logger.warning("Gmail credentials not configured. Set GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET.")
        
        # Active services cache (user_id -> service)
        self._services: Dict[int, Any] = {}
        
        logger.info("Gmail client initialized")
    
    def _get_token_path(self, user_id: int) -> Path:
        """Get the token file path for a user."""
        return self.tokens_dir / f"user_{user_id}_gmail_token.json"
    
    def is_configured(self) -> bool:
        """Check if Gmail is properly configured."""
        return bool(self.client_id and self.client_secret)
    
    def is_authenticated(self, user_id: int) -> bool:
        """Check if a user has authenticated with Gmail."""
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
                detail="Gmail integration not configured. Please set GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET."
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
        
        logger.info(f"Generated Gmail auth URL for user {user_id}")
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
                detail="Gmail integration not configured"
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
            
            logger.info(f"Saved Gmail token for user {user_id}")
            
            # Get user Gmail info
            service = self._build_service(credentials)
            user_info = self._get_gmail_info(service)
            
            return {
                'authenticated': True,
                'user_id': user_id,
                'gmail_info': user_info,
                'scopes': credentials.scopes
            }
            
        except Exception as e:
            logger.error(f"OAuth callback failed for user {user_id}: {str(e)}")
            raise HTTPException(
                status_code=400,
                detail=f"Failed to authenticate with Gmail: {str(e)}"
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
        """Build Gmail API service with credentials."""
        return build('gmail', 'v1', credentials=credentials)
    
    def get_service(self, user_id: int):
        """
        Get or create Gmail service for user.
        
        Args:
            user_id: User ID
            
        Returns:
            Gmail API service object
            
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
                detail="User not authenticated with Gmail. Please authenticate first."
            )
        
        # Build and cache service
        service = self._build_service(credentials)
        self._services[user_id] = service
        
        return service
    
    def _get_gmail_info(self, service) -> Dict[str, Any]:
        """
        Get basic Gmail information for authenticated user.
        
        Args:
            service: Gmail API service
            
        Returns:
            Dict with Gmail info
        """
        try:
            # Get profile information
            profile = service.users().getProfile(userId='me').execute()
            
            # Get labels
            labels_result = service.users().labels().list(userId='me').execute()
            labels = labels_result.get('labels', [])
            
            return {
                'email_address': profile.get('emailAddress'),
                'messages_total': profile.get('messagesTotal', 0),
                'threads_total': profile.get('threadsTotal', 0),
                'label_count': len(labels),
                'labels': [
                    {
                        'id': label['id'],
                        'name': label['name'],
                        'type': label.get('type', 'user'),
                        'message_list_visibility': label.get('messageListVisibility'),
                        'label_list_visibility': label.get('labelListVisibility')
                    }
                    for label in labels[:10]  # Return first 10 labels
                ]
            }
            
        except HttpError as e:
            logger.error(f"Failed to get Gmail info: {str(e)}")
            return {
                'email_address': None,
                'messages_total': 0,
                'threads_total': 0,
                'label_count': 0,
                'labels': []
            }
    
    def revoke_access(self, user_id: int) -> bool:
        """
        Revoke Gmail access and delete stored token.
        
        Args:
            user_id: User ID
            
        Returns:
            True if successful, False otherwise
        """
        try:
            token_path = self._get_token_path(user_id)
            
            if token_path.exists():
                token_path.unlink()
                logger.info(f"Revoked Gmail access for user {user_id}")
            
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
                'message': 'Gmail integration not configured'
            }
        
        token_path = self._get_token_path(user_id)
        
        if not token_path.exists():
            return {
                'configured': True,
                'authenticated': False,
                'message': 'User not authenticated with Gmail'
            }
        
        try:
            credentials = self._load_credentials(user_id)
            
            if not credentials:
                return {
                    'configured': True,
                    'authenticated': False,
                    'message': 'Failed to load credentials'
                }
            
            # Get Gmail info
            service = self._build_service(credentials)
            gmail_info = self._get_gmail_info(service)
            
            return {
                'configured': True,
                'authenticated': True,
                'valid': not credentials.expired,
                'expires_at': credentials.expiry.isoformat() if credentials.expiry else None,
                'scopes': credentials.scopes,
                'gmail_info': gmail_info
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
    # EMAIL OPERATIONS (Commit 78-79)
    # ============================================================
    
    def list_messages(self, user_id: int,
                     max_results: int = 50,
                     label_ids: Optional[List[str]] = None,
                     query: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        List email messages.
        
        Args:
            user_id: User ID
            max_results: Maximum number of messages to return
            label_ids: List of label IDs to filter by
            query: Search query string
            
        Returns:
            List of message summaries
            
        Raises:
            HTTPException: If user not authenticated or operation fails
        """
        service = self.get_service(user_id)
        
        try:
            # Build list parameters
            list_params = {
                'userId': 'me',
                'maxResults': max_results
            }
            
            if label_ids:
                list_params['labelIds'] = label_ids
            
            if query:
                list_params['q'] = query
            
            # Get message list
            response = service.users().messages().list(**list_params).execute()
            messages = response.get('messages', [])
            
            # Get details for each message
            detailed_messages = []
            for msg in messages[:max_results]:
                try:
                    message = service.users().messages().get(
                        userId='me',
                        id=msg['id'],
                        format='metadata',
                        metadataHeaders=['Subject', 'From', 'To', 'Date']
                    ).execute()
                    
                    detailed_messages.append(self._format_message_summary(message))
                except Exception as e:
                    logger.error(f"Failed to get message {msg['id']}: {str(e)}")
                    continue
            
            return detailed_messages
            
        except HttpError as e:
            logger.error(f"Failed to list messages for user {user_id}: {str(e)}")
            raise HTTPException(
                status_code=400,
                detail=f"Failed to list emails: {str(e)}"
            )
    
    def get_message(self, user_id: int, message_id: str,
                   format: str = 'full') -> Dict[str, Any]:
        """
        Get a specific email message.
        
        Args:
            user_id: User ID
            message_id: Message ID
            format: 'full', 'metadata', or 'minimal'
            
        Returns:
            Message details
            
        Raises:
            HTTPException: If user not authenticated or retrieval fails
        """
        service = self.get_service(user_id)
        
        try:
            message = service.users().messages().get(
                userId='me',
                id=message_id,
                format=format
            ).execute()
            
            return self._parse_email_message(message)
            
        except HttpError as e:
            logger.error(f"Failed to get message for user {user_id}: {str(e)}")
            raise HTTPException(
                status_code=404,
                detail=f"Message not found: {str(e)}"
            )
    
    def send_message(self, user_id: int,
                    to: str,
                    subject: str,
                    body: str,
                    body_type: str = 'plain',
                    cc: Optional[str] = None,
                    bcc: Optional[str] = None,
                    attachments: Optional[List[Tuple[str, bytes]]] = None) -> Dict[str, Any]:
        """
        Send an email message.
        
        Args:
            user_id: User ID
            to: Recipient email address(es)
            subject: Email subject
            body: Email body content
            body_type: 'plain' or 'html'
            cc: CC recipient(s)
            bcc: BCC recipient(s)
            attachments: List of (filename, content) tuples
            
        Returns:
            Sent message details
            
        Raises:
            HTTPException: If user not authenticated or sending fails
        """
        service = self.get_service(user_id)
        
        try:
            # Create email message
            message = self._create_email_message(
                to=to,
                subject=subject,
                body=body,
                body_type=body_type,
                cc=cc,
                bcc=bcc,
                attachments=attachments
            )
            
            # Send message
            sent_message = service.users().messages().send(
                userId='me',
                body={'raw': message}
            ).execute()
            
            logger.info(f"Sent email for user {user_id}: {subject}")
            
            return {
                'message_id': sent_message['id'],
                'thread_id': sent_message.get('threadId'),
                'subject': subject,
                'to': to,
                'status': 'sent',
                'timestamp': datetime.utcnow().isoformat()
            }
            
        except HttpError as e:
            logger.error(f"Failed to send email for user {user_id}: {str(e)}")
            raise HTTPException(
                status_code=400,
                detail=f"Failed to send email: {str(e)}"
            )
    
    def reply_to_message(self, user_id: int, message_id: str,
                        reply_body: str,
                        body_type: str = 'plain') -> Dict[str, Any]:
        """
        Reply to an email message.
        
        Args:
            user_id: User ID
            message_id: Original message ID
            reply_body: Reply body content
            body_type: 'plain' or 'html'
            
        Returns:
            Reply message details
            
        Raises:
            HTTPException: If user not authenticated or reply fails
        """
        service = self.get_service(user_id)
        
        try:
            # Get original message
            original = service.users().messages().get(
                userId='me',
                id=message_id,
                format='metadata',
                metadataHeaders=['Subject', 'From', 'To', 'Cc', 'References', 'In-Reply-To']
            ).execute()
            
            # Extract headers for reply
            headers = {h['name'].lower(): h['value'] for h in original.get('payload', {}).get('headers', [])}
            
            # Create reply subject
            subject = headers.get('subject', '')
            if not subject.startswith('Re:'):
                subject = f"Re: {subject}"
            
            # Build recipients
            from_email = headers.get('from', '')
            to_email = headers.get('to', '')
            
            # Create reply message
            message = self._create_email_message(
                to=from_email,  # Reply to sender
                subject=subject,
                body=reply_body,
                body_type=body_type,
                cc=headers.get('cc'),
                references=headers.get('references', ''),
                in_reply_to=headers.get('message-id', message_id)
            )
            
            # Send reply
            reply = service.users().messages().send(
                userId='me',
                body={'raw': message}
            ).execute()
            
            logger.info(f"Sent reply for user {user_id} to message {message_id}")
            
            return {
                'message_id': reply['id'],
                'thread_id': reply.get('threadId'),
                'subject': subject,
                'to': from_email,
                'status': 'sent',
                'timestamp': datetime.utcnow().isoformat()
            }
            
        except HttpError as e:
            logger.error(f"Failed to reply to message for user {user_id}: {str(e)}")
            raise HTTPException(
                status_code=400,
                detail=f"Failed to reply to email: {str(e)}"
            )
    
    def _create_email_message(self, to: str, subject: str, body: str,
                            body_type: str = 'plain',
                            cc: Optional[str] = None,
                            bcc: Optional[str] = None,
                            attachments: Optional[List[Tuple[str, bytes]]] = None,
                            references: Optional[str] = None,
                            in_reply_to: Optional[str] = None) -> str:
        """
        Create an email message in base64 format for Gmail API.
        
        Args:
            to: Recipient(s)
            subject: Email subject
            body: Email body
            body_type: 'plain' or 'html'
            cc: CC recipient(s)
            bcc: BCC recipient(s)
            attachments: List of (filename, content) tuples
            references: References header for threading
            in_reply_to: In-Reply-To header for threading
            
        Returns:
            Base64 encoded email message
        """
        if attachments:
            message = MIMEMultipart()
        else:
            if body_type == 'html':
                message = MIMEMultipart('alternative')
            else:
                message = MIMEMultipart()
        
        # Set headers
        message['to'] = to
        message['subject'] = subject
        
        if cc:
            message['cc'] = cc
        
        if bcc:
            message['bcc'] = bcc
        
        if references:
            message['references'] = references
        
        if in_reply_to:
            message['in-reply-to'] = in_reply_to
        
        # Add body
        if body_type == 'html':
            html_part = MIMEText(body, 'html')
            if attachments:
                message.attach(html_part)
            else:
                # For alternative messages
                plain_part = MIMEText(self._html_to_text(body), 'plain')
                message.attach(plain_part)
                message.attach(html_part)
        else:
            text_part = MIMEText(body, 'plain')
            if attachments:
                message.attach(text_part)
            else:
                message.attach(text_part)
        
        # Add attachments
        if attachments:
            for filename, content in attachments:
                attachment = MIMEBase('application', 'octet-stream')
                attachment.set_payload(content)
                encoders.encode_base64(attachment)
                
                # Add header
                attachment.add_header(
                    'Content-Disposition',
                    f'attachment; filename="{filename}"'
                )
                
                message.attach(attachment)
        
        # Encode message
        raw_message = base64.urlsafe_b64encode(message.as_bytes()).decode('utf-8')
        return raw_message
    
    def _format_message_summary(self, message: Dict[str, Any]) -> Dict[str, Any]:
        """Format message metadata for summary view."""
        headers = {h['name'].lower(): h['value'] for h in message.get('payload', {}).get('headers', [])}
        
        return {
            'id': message['id'],
            'thread_id': message.get('threadId'),
            'subject': headers.get('subject', '(No subject)'),
            'from': headers.get('from', ''),
            'to': headers.get('to', ''),
            'date': headers.get('date', ''),
            'snippet': message.get('snippet', ''),
            'label_ids': message.get('labelIds', []),
            'size_estimate': message.get('sizeEstimate', 0),
            'has_attachments': any(
                part.get('filename') for part in message.get('payload', {}).get('parts', [])
            ) if 'payload' in message else False
        }
    
    def _parse_email_message(self, message: Dict[str, Any]) -> Dict[str, Any]:
        """Parse a full email message."""
        headers = {h['name'].lower(): h['value'] for h in message.get('payload', {}).get('headers', [])}
        
        # Extract body
        body = self._extract_email_body(message.get('payload', {}))
        
        # Extract attachments
        attachments = self._extract_attachments(message.get('payload', {}))
        
        return {
            'id': message['id'],
            'thread_id': message.get('threadId'),
            'subject': headers.get('subject', '(No subject)'),
            'from': headers.get('from', ''),
            'to': headers.get('to', ''),
            'cc': headers.get('cc', ''),
            'bcc': headers.get('bcc', ''),
            'date': headers.get('date', ''),
            'snippet': message.get('snippet', ''),
            'body': body,
            'body_type': self._detect_body_type(message.get('payload', {})),
            'attachments': attachments,
            'label_ids': message.get('labelIds', []),
            'size_estimate': message.get('sizeEstimate', 0),
            'history_id': message.get('historyId')
        }
    
    def _extract_email_body(self, payload: Dict[str, Any]) -> str:
        """Extract the email body from payload."""
        if 'body' in payload and 'data' in payload['body']:
            # Simple message with body data
            body_data = payload['body']['data']
            return base64.urlsafe_b64decode(body_data).decode('utf-8', errors='ignore')
        
        elif 'parts' in payload:
            # Multipart message
            for part in payload['parts']:
                if part.get('mimeType') == 'text/plain' or part.get('mimeType') == 'text/html':
                    if 'body' in part and 'data' in part['body']:
                        body_data = part['body']['data']
                        return base64.urlsafe_b64decode(body_data).decode('utf-8', errors='ignore')
        
        return ''
    
    def _extract_attachments(self, payload: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extract attachments from email payload."""
        attachments = []
        
        def extract_from_parts(parts):
            for part in parts:
                if part.get('filename'):
                    attachment = {
                        'filename': part['filename'],
                        'mime_type': part.get('mimeType', 'application/octet-stream'),
                        'size': part.get('body', {}).get('size', 0),
                        'attachment_id': part.get('body', {}).get('attachmentId'),
                    }
                    attachments.append(attachment)
                
                if 'parts' in part:
                    extract_from_parts(part['parts'])
        
        if 'parts' in payload:
            extract_from_parts(payload['parts'])
        
        return attachments
    
    def _detect_body_type(self, payload: Dict[str, Any]) -> str:
        """Detect the body type (plain/html) of an email."""
        if 'mimeType' in payload:
            if 'text/html' in payload['mimeType']:
                return 'html'
            elif 'text/plain' in payload['mimeType']:
                return 'plain'
        
        if 'parts' in payload:
            for part in payload['parts']:
                if part.get('mimeType') == 'text/html':
                    return 'html'
                elif part.get('mimeType') == 'text/plain':
                    return 'plain'
        
        return 'plain'
    
    def _html_to_text(self, html: str) -> str:
        """Convert HTML to plain text (simplified)."""
        # Remove HTML tags
        import re
        text = re.sub(r'<[^>]+>', ' ', html)
        
        # Replace common HTML entities
        text = text.replace('&nbsp;', ' ')
        text = text.replace('&amp;', '&')
        text = text.replace('&lt;', '<')
        text = text.replace('&gt;', '>')
        text = text.replace('&quot;', '"')
        text = text.replace('&#39;', "'")
        
        # Decode quoted-printable if present
        if '=3D' in text or '=20' in text:
            try:
                text = quopri.decodestring(text.encode()).decode('utf-8', errors='ignore')
            except:
                pass
        
        # Collapse whitespace
        text = ' '.join(text.split())
        
        return text
    
    def get_labels(self, user_id: int) -> List[Dict[str, Any]]:
        """
        Get all Gmail labels for user.
        
        Args:
            user_id: User ID
            
        Returns:
            List of label dictionaries
            
        Raises:
            HTTPException: If user not authenticated or operation fails
        """
        service = self.get_service(user_id)
        
        try:
            response = service.users().labels().list(userId='me').execute()
            labels = response.get('labels', [])
            
            return [
                {
                    'id': label['id'],
                    'name': label['name'],
                    'type': label.get('type', 'user'),
                    'message_list_visibility': label.get('messageListVisibility'),
                    'label_list_visibility': label.get('labelListVisibility'),
                    'messages_total': label.get('messagesTotal', 0),
                    'messages_unread': label.get('messagesUnread', 0),
                    'threads_total': label.get('threadsTotal', 0),
                    'threads_unread': label.get('threadsUnread', 0)
                }
                for label in labels
            ]
            
        except HttpError as e:
            logger.error(f"Failed to get labels for user {user_id}: {str(e)}")
            raise HTTPException(
                status_code=400,
                detail=f"Failed to get labels: {str(e)}"
            )
    
    def search_messages(self, user_id: int, query: str,
                       max_results: int = 50) -> List[Dict[str, Any]]:
        """
        Search email messages by query.
        
        Args:
            user_id: User ID
            query: Search query string
            max_results: Maximum number of results
            
        Returns:
            List of matching message summaries
            
        Raises:
            HTTPException: If user not authenticated or search fails
        """
        return self.list_messages(
            user_id=user_id,
            max_results=max_results,
            query=query
        )
    
    def get_unread_count(self, user_id: int) -> int:
        """
        Get count of unread emails.
        
        Args:
            user_id: User ID
            
        Returns:
            Number of unread emails
            
        Raises:
            HTTPException: If user not authenticated or operation fails
        """
        service = self.get_service(user_id)
        
        try:
            # Search for unread messages
            response = service.users().messages().list(
                userId='me',
                q='is:unread',
                maxResults=1
            ).execute()
            
            # Get total count from result size estimate
            result_size_estimate = response.get('resultSizeEstimate', 0)
            return result_size_estimate
            
        except HttpError as e:
            logger.error(f"Failed to get unread count for user {user_id}: {str(e)}")
            raise HTTPException(
                status_code=400,
                detail=f"Failed to get unread count: {str(e)}"
            )


# Global client instance
_gmail_client: Optional[GmailClient] = None


def get_gmail_client() -> GmailClient:
    """Get or create the global Gmail client."""
    global _gmail_client
    if _gmail_client is None:
        _gmail_client = GmailClient()
    return _gmail_client