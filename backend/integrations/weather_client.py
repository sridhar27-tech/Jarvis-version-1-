"""
OpenWeatherMap Weather Integration for JARVIS v2.0

Provides weather information and forecasts:
- Current weather conditions
- 5-day weather forecast
- Weather alerts
- Multiple location support
- Temperature, humidity, wind, and precipitation data
- Integration with JARVIS user system
"""

import os
import logging
from typing import Optional, Dict, Any, List
from datetime import datetime
import requests

from fastapi import HTTPException

logger = logging.getLogger(__name__)


class WeatherClient:
    """
    OpenWeatherMap API client for JARVIS.
    
    Handles weather data retrieval for current conditions,
    forecasts, and alerts.
    """
    
    # API endpoints
    BASE_URL = "https://api.openweathermap.org/data/2.5"
    CURRENT_WEATHER_URL = f"{BASE_URL}/weather"
    FORECAST_URL = f"{BASE_URL}/forecast"
    ONECALL_URL = "https://api.openweathermap.org/data/3.0/onecall"
    
    def __init__(self):
        """Initialize Weather client with API configuration."""
        self.api_key = os.getenv('OPENWEATHERMAP_API_KEY')
        
        # Validate configuration
        if not self.api_key:
            logger.warning("OpenWeatherMap API key not configured. Set OPENWEATHERMAP_API_KEY.")
        
        logger.info("Weather client initialized")
    
    def is_configured(self) -> bool:
        """Check if Weather API is properly configured."""
        return bool(self.api_key)
    
    def _make_request(self, url: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Make request to OpenWeatherMap API.
        
        Args:
            url: API endpoint URL
            params: Query parameters
            
        Returns:
            API response data
            
        Raises:
            HTTPException: If request fails
        """
        if not self.is_configured():
            raise HTTPException(
                status_code=503,
                detail="Weather API not configured. Please set OPENWEATHERMAP_API_KEY."
            )
        
        # Add API key to params
        params['appid'] = self.api_key
        
        try:
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            
            return response.json()
            
        except requests.Timeout:
            logger.error("Weather API request timed out")
            raise HTTPException(
                status_code=504,
                detail="Weather API request timed out"
            )
        except requests.RequestException as e:
            logger.error(f"Weather API request failed: {str(e)}")
            
            # Try to extract error details
            try:
                error_data = response.json()
                error_msg = error_data.get('message', str(e))
            except:
                error_msg = str(e)
            
            raise HTTPException(
                status_code=response.status_code if response else 500,
                detail=f"Weather API error: {error_msg}"
            )
    
    def get_current_weather(self, location: str,
                           units: str = 'metric',
                           lang: str = 'en') -> Dict[str, Any]:
        """
        Get current weather conditions for a location.
        
        Args:
            location: City name, city,country code, or city,state,country
            units: 'metric', 'imperial', or 'standard'
            lang: Language code
            
        Returns:
            Current weather data
            
        Raises:
            HTTPException: If request fails or location not found
        """
        params = {
            'q': location,
            'units': units,
            'lang': lang
        }
        
        data = self._make_request(self.CURRENT_WEATHER_URL, params)
        
        return self._format_current_weather(data)
    
    def get_current_weather_by_coords(self, lat: float, lon: float,
                                     units: str = 'metric',
                                     lang: str = 'en') -> Dict[str, Any]:
        """
        Get current weather conditions by coordinates.
        
        Args:
            lat: Latitude
            lon: Longitude
            units: 'metric', 'imperial', or 'standard'
            lang: Language code
            
        Returns:
            Current weather data
            
        Raises:
            HTTPException: If request fails
        """
        params = {
            'lat': lat,
            'lon': lon,
            'units': units,
            'lang': lang
        }
        
        data = self._make_request(self.CURRENT_WEATHER_URL, params)
        
        return self._format_current_weather(data)
    
    def get_forecast(self, location: str,
                    units: str = 'metric',
                    lang: str = 'en',
                    days: int = 5) -> Dict[str, Any]:
        """
        Get weather forecast for a location.
        
        Args:
            location: City name, city,country code, or city,state,country
            units: 'metric', 'imperial', or 'standard'
            lang: Language code
            days: Number of days (up to 5 for free tier)
            
        Returns:
            Weather forecast data
            
        Raises:
            HTTPException: If request fails or location not found
        """
        params = {
            'q': location,
            'units': units,
            'lang': lang
        }
        
        data = self._make_request(self.FORECAST_URL, params)
        
        return self._format_forecast(data, days)
    
    def get_forecast_by_coords(self, lat: float, lon: float,
                              units: str = 'metric',
                              lang: str = 'en',
                              days: int = 5) -> Dict[str, Any]:
        """
        Get weather forecast by coordinates.
        
        Args:
            lat: Latitude
            lon: Longitude
            units: 'metric', 'imperial', or 'standard'
            lang: Language code
            days: Number of days (up to 5 for free tier)
            
        Returns:
            Weather forecast data
            
        Raises:
            HTTPException: If request fails
        """
        params = {
            'lat': lat,
            'lon': lon,
            'units': units,
            'lang': lang
        }
        
        data = self._make_request(self.FORECAST_URL, params)
        
        return self._format_forecast(data, days)
    
    def _format_current_weather(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Format current weather data for easier consumption."""
        return {
            'location': {
                'name': data.get('name'),
                'country': data.get('sys', {}).get('country'),
                'coordinates': {
                    'lat': data.get('coord', {}).get('lat'),
                    'lon': data.get('coord', {}).get('lon')
                }
            },
            'weather': {
                'main': data.get('weather', [{}])[0].get('main'),
                'description': data.get('weather', [{}])[0].get('description'),
                'icon': data.get('weather', [{}])[0].get('icon')
            },
            'temperature': {
                'current': data.get('main', {}).get('temp'),
                'feels_like': data.get('main', {}).get('feels_like'),
                'min': data.get('main', {}).get('temp_min'),
                'max': data.get('main', {}).get('temp_max')
            },
            'atmosphere': {
                'pressure': data.get('main', {}).get('pressure'),
                'humidity': data.get('main', {}).get('humidity'),
                'visibility': data.get('visibility')
            },
            'wind': {
                'speed': data.get('wind', {}).get('speed'),
                'direction': data.get('wind', {}).get('deg'),
                'gust': data.get('wind', {}).get('gust')
            },
            'clouds': {
                'coverage': data.get('clouds', {}).get('all')
            },
            'rain': data.get('rain', {}),
            'snow': data.get('snow', {}),
            'timestamp': datetime.fromtimestamp(data.get('dt', 0)).isoformat(),
            'sunrise': datetime.fromtimestamp(data.get('sys', {}).get('sunrise', 0)).isoformat(),
            'sunset': datetime.fromtimestamp(data.get('sys', {}).get('sunset', 0)).isoformat(),
            'timezone': data.get('timezone')
        }
    
    def _format_forecast(self, data: Dict[str, Any], days: int) -> Dict[str, Any]:
        """Format forecast data for easier consumption."""
        # Group forecasts by day
        forecasts_by_day = {}
        
        for forecast in data.get('list', []):
            timestamp = forecast.get('dt')
            date = datetime.fromtimestamp(timestamp).date()
            
            if date not in forecasts_by_day:
                forecasts_by_day[date] = []
            
            forecasts_by_day[date].append({
                'timestamp': datetime.fromtimestamp(timestamp).isoformat(),
                'weather': {
                    'main': forecast.get('weather', [{}])[0].get('main'),
                    'description': forecast.get('weather', [{}])[0].get('description'),
                    'icon': forecast.get('weather', [{}])[0].get('icon')
                },
                'temperature': {
                    'temp': forecast.get('main', {}).get('temp'),
                    'feels_like': forecast.get('main', {}).get('feels_like'),
                    'min': forecast.get('main', {}).get('temp_min'),
                    'max': forecast.get('main', {}).get('temp_max')
                },
                'atmosphere': {
                    'pressure': forecast.get('main', {}).get('pressure'),
                    'humidity': forecast.get('main', {}).get('humidity')
                },
                'wind': {
                    'speed': forecast.get('wind', {}).get('speed'),
                    'direction': forecast.get('wind', {}).get('deg'),
                    'gust': forecast.get('wind', {}).get('gust')
                },
                'clouds': forecast.get('clouds', {}).get('all'),
                'rain': forecast.get('rain', {}).get('3h', 0),
                'snow': forecast.get('snow', {}).get('3h', 0),
                'pop': forecast.get('pop', 0)  # Probability of precipitation
            })
        
        # Limit to requested number of days
        sorted_dates = sorted(forecasts_by_day.keys())[:days]
        
        return {
            'location': {
                'name': data.get('city', {}).get('name'),
                'country': data.get('city', {}).get('country'),
                'coordinates': {
                    'lat': data.get('city', {}).get('coord', {}).get('lat'),
                    'lon': data.get('city', {}).get('coord', {}).get('lon')
                }
            },
            'forecast_days': len(sorted_dates),
            'forecasts': {
                str(date): forecasts_by_day[date]
                for date in sorted_dates
            },
            'daily_summary': [
                self._summarize_day_forecast(date, forecasts_by_day[date])
                for date in sorted_dates
            ]
        }
    
    def _summarize_day_forecast(self, date, forecasts: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Summarize a day's forecast into daily min/max/avg values."""
        temps = [f['temperature']['temp'] for f in forecasts]
        humidities = [f['atmosphere']['humidity'] for f in forecasts]
        wind_speeds = [f['wind']['speed'] for f in forecasts]
        
        # Find most common weather condition
        weather_conditions = [f['weather']['main'] for f in forecasts]
        most_common_weather = max(set(weather_conditions), key=weather_conditions.count)
        
        # Find description for most common weather
        weather_desc = next(
            f['weather']['description']
            for f in forecasts
            if f['weather']['main'] == most_common_weather
        )
        
        # Calculate rain/snow totals
        total_rain = sum(f['rain'] for f in forecasts)
        total_snow = sum(f['snow'] for f in forecasts)
        
        # Average probability of precipitation
        avg_pop = sum(f['pop'] for f in forecasts) / len(forecasts)
        
        return {
            'date': str(date),
            'weather': {
                'main': most_common_weather,
                'description': weather_desc
            },
            'temperature': {
                'min': min(temps),
                'max': max(temps),
                'avg': sum(temps) / len(temps)
            },
            'humidity': {
                'min': min(humidities),
                'max': max(humidities),
                'avg': sum(humidities) / len(humidities)
            },
            'wind': {
                'min': min(wind_speeds),
                'max': max(wind_speeds),
                'avg': sum(wind_speeds) / len(wind_speeds)
            },
            'precipitation': {
                'rain_total': total_rain,
                'snow_total': total_snow,
                'probability': avg_pop
            }
        }
    
    def search_location(self, query: str, limit: int = 5) -> List[Dict[str, Any]]:
        """
        Search for locations by name.
        
        Args:
            query: Location search query
            limit: Maximum number of results
            
        Returns:
            List of matching locations
            
        Raises:
            HTTPException: If request fails
        """
        # Use geocoding API
        url = "http://api.openweathermap.org/geo/1.0/direct"
        params = {
            'q': query,
            'limit': limit
        }
        
        data = self._make_request(url, params)
        
        return [
            {
                'name': location.get('name'),
                'country': location.get('country'),
                'state': location.get('state'),
                'lat': location.get('lat'),
                'lon': location.get('lon')
            }
            for location in data
        ]
    
    def get_weather_alerts(self, lat: float, lon: float) -> List[Dict[str, Any]]:
        """
        Get weather alerts for a location.
        
        Note: Requires One Call API subscription (not available on free tier).
        This is a placeholder for the full implementation.
        
        Args:
            lat: Latitude
            lon: Longitude
            
        Returns:
            List of weather alerts
            
        Raises:
            HTTPException: If request fails or feature not available
        """
        logger.warning("Weather alerts require One Call API 3.0 subscription")
        
        # For free tier, return empty list
        # To implement properly, use One Call API 3.0 with subscription
        return []
    
    def get_air_quality(self, lat: float, lon: float) -> Dict[str, Any]:
        """
        Get air quality data for a location.
        
        Args:
            lat: Latitude
            lon: Longitude
            
        Returns:
            Air quality data
            
        Raises:
            HTTPException: If request fails
        """
        url = "http://api.openweathermap.org/data/2.5/air_pollution"
        params = {
            'lat': lat,
            'lon': lon
        }
        
        data = self._make_request(url, params)
        
        if not data.get('list'):
            return {}
        
        aqi_data = data['list'][0]
        
        # AQI levels: 1 = Good, 2 = Fair, 3 = Moderate, 4 = Poor, 5 = Very Poor
        aqi_labels = {
            1: 'Good',
            2: 'Fair',
            3: 'Moderate',
            4: 'Poor',
            5: 'Very Poor'
        }
        
        aqi_value = aqi_data.get('main', {}).get('aqi', 0)
        
        return {
            'aqi': aqi_value,
            'aqi_label': aqi_labels.get(aqi_value, 'Unknown'),
            'timestamp': datetime.fromtimestamp(aqi_data.get('dt', 0)).isoformat(),
            'components': aqi_data.get('components', {}),
            'coordinates': {
                'lat': data.get('coord', {}).get('lat'),
                'lon': data.get('coord', {}).get('lon')
            }
        }


# Global client instance
_weather_client: Optional[WeatherClient] = None


def get_weather_client() -> WeatherClient:
    """Get or create the global Weather client."""
    global _weather_client
    if _weather_client is None:
        _weather_client = WeatherClient()
    return _weather_client