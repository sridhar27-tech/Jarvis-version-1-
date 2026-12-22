# Google Calendar Integration Setup Guide

This guide will help you set up Google Calendar integration with JARVIS v2.0.

## Overview

JARVIS can connect to your Google Calendar to:
- Read your calendar events
- Create new events
- Update and delete events
- Smart scheduling with conflict detection
- Natural language event parsing (coming soon)

## Setup Steps

### 1. Create Google Cloud Project

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Click "Select a Project" → "New Project"
3. Enter project name: "JARVIS Calendar Integration"
4. Click "Create"

### 2. Enable Google Calendar API

1. In your project, go to "APIs & Services" → "Library"
2. Search for "Google Calendar API"
3. Click on it and press "Enable"
4. Wait for activation (usually instant)

### 3. Create OAuth 2.0 Credentials

1. Go to "APIs & Services" → "Credentials"
2. Click "Create Credentials" → "OAuth client ID"
3. If prompted, configure OAuth consent screen:
   - User Type: External (for personal use)
   - App name: JARVIS AI Assistant
   - User support email: Your email
   - Developer contact: Your email
   - Scopes: Add "calendar" and "calendar.events"
   - Test users: Add your email
   - Click "Save and Continue"

4. Back in Credentials, create OAuth client ID:
   - Application type: **Web application**
   - Name: JARVIS Calendar
   - Authorized redirect URIs: Add these:
     - `http://localhost:8000/integrations/google/callback`
     - `http://localhost:3000/integrations/google/callback` (for frontend)
   - Click "Create"

5. Download credentials:
   - Copy the Client ID
   - Copy the Client Secret
   - Click "OK"

### 4. Configure JARVIS

1. Open your `.env` file in the JARVIS backend directory
2. Add or update these variables:

```env
# Google Calendar & Gmail
GOOGLE_CLIENT_ID=your-client-id-here.apps.googleusercontent.com
GOOGLE_CLIENT_SECRET=your-client-secret-here
GOOGLE_REDIRECT_URI=http://localhost:8000/integrations/google/callback
```

3. Save the file

### 5. Restart JARVIS Backend

```bash
cd backend
python main.py
```

Or use the start script:
```bash
./start_backend.bat
```

## Authentication Flow

### For Users

1. **Login to JARVIS**
   ```bash
   POST /auth/login
   {
     "username": "your_username",
     "password": "your_password"
   }
   ```
   Save the returned `access_token`.

2. **Start Google Calendar Authentication**
   ```bash
   GET /integrations/google/calendar/auth
   Headers: Authorization: Bearer YOUR_ACCESS_TOKEN
   ```
   
   Response:
   ```json
   {
     "auth_url": "https://accounts.google.com/o/oauth2/auth?...",
     "message": "Please visit the auth_url to authorize JARVIS",
     "instructions": [...]
   }
   ```

3. **Visit the auth_url**
   - Open the `auth_url` in your browser
   - Sign in to your Google account
   - Review permissions and click "Allow"
   - You'll be redirected back to JARVIS

4. **Verify Authentication**
   ```bash
   GET /integrations/google/calendar/status
   Headers: Authorization: Bearer YOUR_ACCESS_TOKEN
   ```
   
   Response:
   ```json
   {
     "configured": true,
     "authenticated": true,
     "valid": true,
     "calendar_info": {
       "primary_calendar": "your-email@gmail.com",
       "calendar_count": 3,
       "calendars": [...]
     }
   }
   ```

## API Endpoints

### Authentication

- **GET /integrations/google/calendar/auth** - Start OAuth flow
  - Requires: JWT token
  - Returns: Authorization URL

- **GET /integrations/google/callback** - OAuth callback (automatic)
  - Query params: code, state
  - Handles token exchange
  - Redirects to frontend

- **GET /integrations/google/calendar/status** - Check auth status
  - Requires: JWT token
  - Returns: Authentication details

- **DELETE /integrations/google/calendar/revoke** - Revoke access
  - Requires: JWT token
  - Removes stored tokens

- **GET /integrations/google/calendar/info** - Integration info
  - Requires: JWT token
  - Returns: Setup instructions and features

## Token Storage

Tokens are stored securely in:
```
backend/data/tokens/google/user_{user_id}_calendar_token.json
```

Each user has their own token file with:
- Access token
- Refresh token (automatically refreshed when expired)
- Expiration time
- Scopes
- Created/refreshed timestamps

## Security Features

1. **OAuth2 with PKCE** - Industry standard authentication
2. **Token Auto-refresh** - Tokens automatically refresh when expired
3. **Per-user Storage** - Each user has separate tokens
4. **Secure Storage** - Tokens stored in protected data directory
5. **Scope Limitation** - Only requests necessary calendar permissions

## Scopes Requested

JARVIS requests these Google Calendar scopes:
- `https://www.googleapis.com/auth/calendar` - Full calendar access
- `https://www.googleapis.com/auth/calendar.events` - Event management
- `https://www.googleapis.com/auth/calendar.readonly` - Read-only access

## Troubleshooting

### "Google Calendar not configured"
- Ensure GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET are set in .env
- Restart the backend after adding credentials

### "Invalid redirect URI"
- Make sure the redirect URI in Google Cloud Console matches exactly
- Check for typos (http vs https, trailing slashes)

### "Access denied" or "Unauthorized"
- User needs to authenticate first via /auth endpoint
- Check if JWT token is valid and not expired

### "Token expired"
- Tokens are automatically refreshed
- If refresh fails, user needs to re-authenticate

### "Failed to load credentials"
- Token file may be corrupted
- Delete the token file and re-authenticate
- File location: `backend/data/tokens/google/user_X_calendar_token.json`

## Development Mode

For development, you can use the OAuth consent screen in "Testing" mode:
- Add test users in Google Cloud Console
- Only those users can authenticate
- No Google verification required
- Perfect for testing

## Production Deployment

For production:
1. Submit OAuth consent screen for verification
2. Update redirect URIs to use your domain
3. Use HTTPS for all callbacks
4. Consider using a secrets manager for credentials
5. Implement proper token encryption at rest

## Next Steps

After authentication is set up, you can use calendar features:
- **Commit 75**: Calendar event CRUD operations
- **Coming soon**: Smart scheduling
- **Coming soon**: Natural language event creation
- **Coming soon**: Conflict detection and resolution

## Testing

Test the integration:

```python
# In Python
import requests

# 1. Login
response = requests.post('http://localhost:8000/auth/login', json={
    'username': 'testuser',
    'password': 'testpass'
})
token = response.json()['access_token']

# 2. Start auth flow
headers = {'Authorization': f'Bearer {token}'}
response = requests.get('http://localhost:8000/integrations/google/calendar/auth', headers=headers)
print(response.json()['auth_url'])

# 3. Visit the URL, complete auth in browser

# 4. Check status
response = requests.get('http://localhost:8000/integrations/google/calendar/status', headers=headers)
print(response.json())
```

## Support

For issues or questions:
1. Check the [Google Calendar API documentation](https://developers.google.com/calendar/api/v3/reference)
2. Review JARVIS logs in `backend/logs/jarvis.log`
3. Check API documentation at `http://localhost:8000/docs`

## License

This integration uses Google Calendar API which is subject to [Google's Terms of Service](https://developers.google.com/terms).
