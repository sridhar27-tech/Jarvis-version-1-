"""
JARVIS Weather Skill
Handles weather-related queries using natural language.

This skill integrates with OpenWeatherMap API to:
- Check current weather conditions
- Get weather forecasts
- Provide weather alerts
- Answer questions about weather
"""

from .base_skill import BaseSkill
from typing import Optional, Dict, Any
import re
from datetime import datetime
import logging

# Import weather client if available
try:
    from ...integrations.weather_client import get_weather_client
    WEATHER_AVAILABLE = True
except ImportError:
    WEATHER_AVAILABLE = False

logger = logging.getLogger(__name__)


class WeatherSkill(BaseSkill):
    """Skill for handling weather queries using natural language"""
    
    def __init__(self):
        """Initialize weather skill with patterns"""
        super().__init__()
        
        # Weather query patterns
        self.current_weather_patterns = [
            r"(what(?:'s| is) the weather)",
            r"(how(?:'s| is) the weather)",
            r"(weather (?:today|now|current))",
            r"(current (?:weather )?conditions)",
            r"(is it (?:raining|snowing|sunny|cloudy))"
        ]
        
        self.forecast_patterns = [
            r"(weather (?:tomorrow|this week|forecast))",
            r"(forecast for)",
            r"(will it (?:rain|snow))",
            r"(weather (?:on|for) (?:monday|tuesday|wednesday|thursday|friday|saturday|sunday))",
            r"(how (?:will|is) the weather (?:be )?(?:tomorrow|this week))"
        ]
        
        self.temperature_patterns = [
            r"(what(?:'s| is) the temperature)",
            r"(how (?:hot|cold|warm) is it)",
            r"(temperature (?:today|now|outside))"
        ]
        
        # Location patterns
        self.location_patterns = [
            r"(?:in|at|for) ([A-Z][a-zA-Z\s,]+)",
            r"(?:weather )?(?:in|at|for) ([A-Z][a-zA-Z\s,]+)",
        ]
        
        logger.info("Weather skill initialized")
    
    def can_handle(self, query: str) -> bool:
        """
        Check if query is asking about weather.
        
        Args:
            query: User's input query
            
        Returns:
            bool: True if query is weather related
        """
        if not WEATHER_AVAILABLE:
            return False
        
        query_lower = query.lower().strip()
        
        # Check all patterns
        all_patterns = (
            self.current_weather_patterns +
            self.forecast_patterns +
            self.temperature_patterns
        )
        
        for pattern in all_patterns:
            if re.search(pattern, query_lower):
                return True
        
        # Check for weather keywords
        weather_keywords = [
            "weather", "temperature", "forecast", "rain", "snow",
            "sunny", "cloudy", "wind", "storm", "hot", "cold"
        ]
        
        for keyword in weather_keywords:
            if keyword in query_lower:
                return True
        
        return False
    
    def execute(self, query: str, context: Optional[Dict[str, Any]] = None) -> str:
        """
        Handle weather-related queries.
        
        Args:
            query: User's query
            context: Optional context information (including location)
            
        Returns:
            str: Weather response
        """
        if not WEATHER_AVAILABLE:
            return "I'm sorry, the weather service is not available. Please configure OpenWeatherMap API key."
        
        try:
            client = get_weather_client()
            
            # Check if weather API is configured
            if not client.is_configured():
                return (
                    "Weather service is not configured. "
                    "Please set OPENWEATHERMAP_API_KEY in your environment variables."
                )
            
            query_lower = query.lower()
            
            # Extract location from query
            location = self._extract_location(query, context)
            
            if not location:
                # Use default location from context or ask user
                location = context.get('default_location', 'London') if context else 'London'
            
            # Determine intent
            if self._matches_patterns(query_lower, self.forecast_patterns):
                return self._handle_forecast(location, query_lower)
            elif self._matches_patterns(query_lower, self.temperature_patterns):
                return self._handle_temperature(location)
            elif self._matches_patterns(query_lower, self.current_weather_patterns):
                return self._handle_current_weather(location)
            else:
                # Default to current weather
                return self._handle_current_weather(location)
                
        except Exception as e:
            logger.error(f"Error in weather skill: {str(e)}")
            return f"I'm having trouble getting weather information right now. Error: {str(e)}"
    
    def _matches_patterns(self, query: str, patterns: list) -> bool:
        """Check if query matches any pattern in the list."""
        for pattern in patterns:
            if re.search(pattern, query):
                return True
        return False
    
    def _extract_location(self, query: str, context: Optional[Dict] = None) -> Optional[str]:
        """Extract location from query."""
        # Try to find location in query
        for pattern in self.location_patterns:
            match = re.search(pattern, query)
            if match:
                location = match.group(1).strip()
                # Remove trailing punctuation
                location = location.rstrip('.,?!')
                return location
        
        # Try context
        if context and 'location' in context:
            return context['location']
        
        return None
    
    def _handle_current_weather(self, location: str) -> str:
        """Handle current weather queries."""
        client = get_weather_client()
        
        try:
            weather = client.get_current_weather(location)
            
            loc_name = weather['location']['name']
            country = weather['location']['country']
            
            weather_main = weather['weather']['main']
            weather_desc = weather['weather']['description']
            
            temp = weather['temperature']['current']
            feels_like = weather['temperature']['feels_like']
            
            humidity = weather['atmosphere']['humidity']
            wind_speed = weather['wind']['speed']
            
            response = f"Current weather in {loc_name}, {country}:\n\n"
            response += f"Conditions: {weather_desc.capitalize()}\n"
            response += f"Temperature: {temp}°C (feels like {feels_like}°C)\n"
            response += f"Humidity: {humidity}%\n"
            response += f"Wind speed: {wind_speed} m/s"
            
            # Add rain/snow info if present
            if weather.get('rain'):
                rain_1h = weather['rain'].get('1h', 0)
                if rain_1h > 0:
                    response += f"\nRain: {rain_1h}mm in the last hour"
            
            if weather.get('snow'):
                snow_1h = weather['snow'].get('1h', 0)
                if snow_1h > 0:
                    response += f"\nSnow: {snow_1h}mm in the last hour"
            
            return response
            
        except Exception as e:
            logger.error(f"Failed to get current weather: {str(e)}")
            return f"I couldn't get the weather for '{location}'. Please check the location name and try again."
    
    def _handle_forecast(self, location: str, query: str) -> str:
        """Handle weather forecast queries."""
        client = get_weather_client()
        
        # Determine number of days
        if "tomorrow" in query:
            days = 2  # Today and tomorrow
            day_desc = "tomorrow"
        elif "week" in query:
            days = 5
            day_desc = "this week"
        else:
            days = 3
            day_desc = "the next few days"
        
        try:
            forecast = client.get_forecast(location, days=days)
            
            loc_name = forecast['location']['name']
            country = forecast['location']['country']
            
            response = f"Weather forecast for {loc_name}, {country} ({day_desc}):\n\n"
            
            # Show daily summaries
            for day_summary in forecast['daily_summary']:
                date = day_summary['date']
                weather_desc = day_summary['weather']['description']
                temp_min = day_summary['temperature']['min']
                temp_max = day_summary['temperature']['max']
                rain_total = day_summary['precipitation']['rain_total']
                pop = day_summary['precipitation']['probability']
                
                # Format date nicely
                date_obj = datetime.fromisoformat(date)
                date_str = date_obj.strftime("%A, %b %d")
                
                response += f"{date_str}:\n"
                response += f"  {weather_desc.capitalize()}\n"
                response += f"  Temperature: {temp_min:.1f}°C to {temp_max:.1f}°C\n"
                
                if pop > 0.3:  # Show precipitation if probability > 30%
                    response += f"  Precipitation chance: {pop*100:.0f}%\n"
                
                if rain_total > 0:
                    response += f"  Rain: {rain_total:.1f}mm\n"
                
                response += "\n"
            
            return response.strip()
            
        except Exception as e:
            logger.error(f"Failed to get weather forecast: {str(e)}")
            return f"I couldn't get the forecast for '{location}'. Please check the location name and try again."
    
    def _handle_temperature(self, location: str) -> str:
        """Handle temperature queries."""
        client = get_weather_client()
        
        try:
            weather = client.get_current_weather(location)
            
            loc_name = weather['location']['name']
            country = weather['location']['country']
            
            temp = weather['temperature']['current']
            feels_like = weather['temperature']['feels_like']
            temp_min = weather['temperature']['min']
            temp_max = weather['temperature']['max']
            
            response = f"Temperature in {loc_name}, {country}:\n\n"
            response += f"Current: {temp}°C (feels like {feels_like}°C)\n"
            response += f"Today's range: {temp_min}°C to {temp_max}°C"
            
            return response
            
        except Exception as e:
            logger.error(f"Failed to get temperature: {str(e)}")
            return f"I couldn't get the temperature for '{location}'. Please check the location name and try again."
    
    def get_info(self) -> Dict[str, Any]:
        """Get enhanced skill information."""
        base_info = super().get_info()
        
        features = [
            "Check current weather conditions",
            "Get weather forecasts up to 5 days",
            "Temperature information",
            "Precipitation forecasts",
            "Wind and humidity data",
            "Multiple location support",
            "OpenWeatherMap integration"
        ]
        
        base_info.update({
            "version": "1.0",
            "features": features,
            "integrations": ["OpenWeatherMap"],
            "weather_available": WEATHER_AVAILABLE
        })
        
        return base_info


# Create skill instance
weather_skill = WeatherSkill()