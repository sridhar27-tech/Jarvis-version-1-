"""
JARVIS v2.0 Integrations

Third-party service integrations:
- Home Assistant (smart home)
- MQTT client
- Google Calendar (OAuth2 + API)
- Gmail
- Spotify
- Weather services
- News feeds
- Browser automation
"""

from .home_assistant import HomeAssistantClient, get_home_assistant_client
from .mqtt_client import MQTTClient, get_mqtt_client
from .google_calendar import GoogleCalendarClient, get_calendar_client
from .gmail_client import GmailClient, get_gmail_client
from .spotify_client import SpotifyClient, get_spotify_client
from .weather_client import WeatherClient, get_weather_client
from .rss_client import RSSClient, get_rss_client
from .browser_automation import BrowserAutomation, WebScraper, get_browser, close_browser

__version__ = "2.0.0"

__all__ = [
    'HomeAssistantClient',
    'get_home_assistant_client',
    'MQTTClient',
    'get_mqtt_client',
    'GoogleCalendarClient',
    'get_calendar_client',
    'GmailClient',
    'get_gmail_client',
    'SpotifyClient',
    'get_spotify_client',
    'WeatherClient',
    'get_weather_client',
    'RSSClient',
    'get_rss_client',
    'BrowserAutomation',
    'WebScraper',
    'get_browser',
    'close_browser',
]
