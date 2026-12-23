"""
OpenWeatherMap Integration for JARVIS v2.0

Provides weather data and forecasts:
- Current weather conditions
- 5-day weather forecast
- Weather alerts
- Multi-city support
- Temperature, humidity, wind, pressure data
- Weather descriptions and icons
"""

import os
import logging
from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta
import requests
from fastapi import HTTPException

logger = logging.getLogger(__name__)


class WeatherClient:
    """
    OpenWeatherMap API client for JARVIS.
    
    Handles weather data retrieval and forecast management.
    Uses free tier API (up to 60 calls/minute, 1,000,000 calls/month).
    """
    
    API_BASE_URL = "https://api.openweathermap.org/data/2.5"
    GEO_API_URL = "http://api.openweathermap.org/geo/1.0"
    
    def __init__(self):
        """Initialize weather client with API key."""
        self.api_key = os.getenv('OPENWEATHERMAP_API_KEY')
        
        if not self.api_key:
            logger.warning("OpenWeatherMap API key not configured. Set OPENWEATHERMAP_API_KEY.")
        
        # Cache for coordinates (city -> lat/lon)
        self._coord_cache: Dict[str, Dict[str, float]] = {}
        
        logger.info("Weather client initialized")
    
    def is_configured(self) -> bool:
        """Check if weather client is properly configured."""
        return bool(self.api_key)
    
    def _make_request(self, endpoint: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Make request to OpenWeatherMap API.
        
        Args:
            endpoint: API endpoint
            params: Query parameters
            
        Returns:
            API response data
            
        Raises:
            HTTPException: If request fails
        """
        if not self.is_configured():
            raise HTTPException(
                status_code=503,
                detail="Weather service not configured. Please set OPENWEATHERMAP_API_KEY."
            )
        
        # Add API key to params
        params['appid'] = self.api_key
        
        try:
            url = f"{self.API_BASE_URL}/{endpoint}"
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            
            return response.json()
            
        except requests.Timeout:
            logger.error("Weather API request timed out")
            raise HTTPException(
                status_code=504,
                detail="Weather service request timed out"
            )
        except requests.RequestException as e:
            logger.error(f"Weather API request failed: {str(e)}")
            raise HTTPException(
                status_code=500,
                detail=f"Weather service error: {str(e)}"
            )
    
    def _get_coordinates(self, city: str, country_code: Optional[str] = None) -> Dict[str, float]:
        """
        Get coordinates for a city using geocoding API.
        
        Args:
            city: City name
            country_code: Optional 2-letter country code (ISO 3166)
            
        Returns:
            Dict with 'lat' and 'lon' keys
            
        Raises:
            HTTPException: If geocoding fails
        """
        # Check cache first
        cache_key = f"{city}_{country_code or ''}"
        if cache_key in self._coord_cache:
            return self._coord_cache[cache_key]
        
        # Build query
        query = city
        if country_code:
            query = f"{city},{country_code}"
        
        try:
            url = f"{self.GEO_API_URL}/direct"
            params = {
                'q': query,
                'limit': 1,
                'appid': self.api_key
            }
            
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            
            if not data or len(data) == 0:
                raise HTTPException(
                    status_code=404,
                    detail=f"City '{city}' not found"
                )
            
            coords = {
                'lat': data[0]['lat'],
                'lon': data[0]['lon']
            }
            
            # Cache the result
            self._coord_cache[cache_key] = coords
            
            return coords
            
        except requests.RequestException as e:
            logger.error(f"Geocoding request failed: {str(e)}")
            raise HTTPException(
                status_code=500,
                detail=f"Failed to find coordinates for city: {str(e)}"
            )
    
    def get_current_weather(self, city: Optional[str] = None,
                           lat: Optional[float] = None,
                           lon: Optional[float] = None,
                           country_code: Optional[str] = None,
                           units: str = 'metric') -> Dict[str, Any]:
        """
        Get current weather conditions.
        
        Args:
            city: City name (required if lat/lon not provided)
            lat: Latitude (required if city not provided)
            lon: Longitude (required if city not provided)
            country_code: Optional 2-letter country code for city
            units: 'metric' (Celsius), 'imperial' (Fahrenheit), or 'standard' (Kelvin)
            
        Returns:
            Current weather data
            
        Raises:
            HTTPException: If request fails or parameters invalid
        """
        params = {'units': units}
        
        # Get coordinates
        if city:
            coords = self._get_coordinates(city, country_code)
            params['lat'] = coords['lat']
            params['lon'] = coords['lon']
        elif lat is not None and lon is not None:
            params['lat'] = lat
            params['lon'] = lon
        else:
            raise HTTPException(
                status_code=400,
                detail="Either city or lat/lon coordinates must be provided"
            )
        
        # Get weather data
        data = self._make_request('weather', params)
        
        # Format response
        return self._format_current_weather(data, units)
    
    def get_forecast(self, city: Optional[str] = None,
                    lat: Optional[float] = None,
                    lon: Optional[float] = None,
                    country_code: Optional[str] = None,
                    units: str = 'metric',
                    days: int = 5) -> Dict[str, Any]:
        """
        Get weather forecast (up to 5 days).
        
        Args:
            city: City name (required if lat/lon not provided)
            lat: Latitude (required if city not provided)
            lon: Longitude (required if city not provided)
            country_code: Optional 2-letter country code for city
            units: 'metric' (Celsius), 'imperial' (Fahrenheit), or 'standard' (Kelvin)
            days: Number of days to forecast (1-5)
            
        Returns:
            Forecast data
            
        Raises:
            HTTPException: If request fails or parameters invalid
        """
        if days < 1 or days > 5:
            raise HTTPException(
                status_code=400,
                detail="Days parameter must be between 1 and 5"
            )
        
        params = {'units': units}
        
        # Get coordinates
        if city:
            coords = self._get_coordinates(city, country_code)
            params['lat'] = coords['lat']
            params['lon'] = coords['lon']
        elif lat is not None and lon is not None:
            params['lat'] = lat
            params['lon'] = lon
        else:
            raise HTTPException(
                status_code=400,
                detail="Either city or lat/lon coordinates must be provided"
            )
        
        # Get forecast data (5 day / 3 hour)
        data = self._make_request('forecast', params)
        
        # Format and filter response
        return self._format_forecast(data, units, days)
    
    def get_weather_alerts(self, lat: float, lon: float) -> List[Dict[str, Any]]:
        """
        Get weather alerts for a location.
        
        Note: Weather alerts require One Call API 3.0 (paid tier).
        This is a placeholder for future implementation.
        
        Args:
            lat: Latitude
            lon: Longitude
            
        Returns:
            List of weather alerts
        """
        logger.warning("Weather alerts require One Call API 3.0 (paid tier)")
        return []
    
    def _format_current_weather(self, data: Dict[str, Any], units: str) -> Dict[str, Any]:
        """Format current weather data for easier consumption."""
        # Determine temperature unit symbol
        temp_unit = '°C' if units == 'metric' else '°F' if units == 'imperial' else 'K'
        wind_unit = 'm/s' if units == 'metric' else 'mph' if units == 'imperial' else 'm/s'
        
        # Extract main weather info
        main = data.get('main', {})
        weather = data.get('weather', [{}])[0]
        wind = data.get('wind', {})
        clouds = data.get('clouds', {})
        sys = data.get('sys', {})
        
        # Calculate sunrise/sunset times
        sunrise = datetime.fromtimestamp(sys.get('sunrise', 0)) if sys.get('sunrise') else None
        sunset = datetime.fromtimestamp(sys.get('sunset', 0)) if sys.get('sunset') else None
        
        return {
            'location': {
                'city': data.get('name', 'Unknown'),
                'country': sys.get('country', 'Unknown'),
                'coordinates': {
                    'lat': data.get('coord', {}).get('lat'),
                    'lon': data.get('coord', {}).get('lon')
                }
            },
            'current': {
                'temperature': main.get('temp'),
                'feels_like': main.get('feels_like'),
                'temp_min': main.get('temp_min'),
                'temp_max': main.get('temp_max'),
                'temp_unit': temp_unit,
                'humidity': main.get('humidity'),  # percentage
                'pressure': main.get('pressure'),  # hPa
                'description': weather.get('description', 'Unknown'),
                'main': weather.get('main', 'Unknown'),
                'icon': weather.get('icon'),
                'wind': {
                    'speed': wind.get('speed'),
                    'direction': wind.get('deg'),  # degrees
                    'unit': wind_unit
                },
                'clouds': clouds.get('all'),  # percentage
                'visibility': data.get('visibility', 0) // 1000,  # km
                'sunrise': sunrise.isoformat() if sunrise else None,
                'sunset': sunset.isoformat() if sunset else None
            },
            'timestamp': datetime.fromtimestamp(data.get('dt', 0)).isoformat(),
            'units': units
        }
    
    def _format_forecast(self, data: Dict[str, Any], units: str, days: int) -> Dict[str, Any]:
        """Format forecast data for easier consumption."""
        temp_unit = '°C' if units == 'metric' else '°F' if units == 'imperial' else 'K'
        
        # Group forecast by day
        forecast_list = data.get('list', [])
        daily_forecasts = {}
        
        # Calculate cutoff time for the number of days requested
        now = datetime.utcnow()
        cutoff_time = now + timedelta(days=days)
        
        for item in forecast_list:
            # Parse timestamp
            dt = datetime.fromtimestamp(item.get('dt', 0))
            
            # Skip if beyond requested days
            if dt > cutoff_time:
                continue
            
            # Get date string (YYYY-MM-DD)
            date_str = dt.date().isoformat()
            
            # Initialize day if not exists
            if date_str not in daily_forecasts:
                daily_forecasts[date_str] = {
                    'date': date_str,
                    'day_name': dt.strftime('%A'),
                    'forecasts': [],
                    'temp_min': float('inf'),
                    'temp_max': float('-inf'),
                    'dominant_weather': {}
                }
            
            # Extract forecast data
            main = item.get('main', {})
            weather = item.get('weather', [{}])[0]
            wind = item.get('wind', {})
            
            forecast_item = {
                'time': dt.strftime('%H:%M'),
                'timestamp': dt.isoformat(),
                'temperature': main.get('temp'),
                'feels_like': main.get('feels_like'),
                'humidity': main.get('humidity'),
                'pressure': main.get('pressure'),
                'description': weather.get('description'),
                'main': weather.get('main'),
                'icon': weather.get('icon'),
                'wind_speed': wind.get('speed'),
                'clouds': item.get('clouds', {}).get('all'),
                'rain_probability': item.get('pop', 0) * 100  # Probability of precipitation
            }
            
            # Add to day's forecasts
            daily_forecasts[date_str]['forecasts'].append(forecast_item)
            
            # Update min/max temperatures
            temp = main.get('temp', 0)
            daily_forecasts[date_str]['temp_min'] = min(daily_forecasts[date_str]['temp_min'], temp)
            daily_forecasts[date_str]['temp_max'] = max(daily_forecasts[date_str]['temp_max'], temp)
            
            # Track dominant weather condition
            weather_main = weather.get('main', 'Unknown')
            if weather_main not in daily_forecasts[date_str]['dominant_weather']:
                daily_forecasts[date_str]['dominant_weather'][weather_main] = 0
            daily_forecasts[date_str]['dominant_weather'][weather_main] += 1
        
        # Format daily summaries
        formatted_days = []
        for date_str in sorted(daily_forecasts.keys()):
            day_data = daily_forecasts[date_str]
            
            # Find most common weather condition
            dominant = max(day_data['dominant_weather'].items(), key=lambda x: x[1])[0]
            
            formatted_days.append({
                'date': day_data['date'],
                'day_name': day_data['day_name'],
                'temp_min': day_data['temp_min'],
                'temp_max': day_data['temp_max'],
                'temp_unit': temp_unit,
                'dominant_weather': dominant,
                'forecasts': day_data['forecasts']
            })
        
        # Get location info
        city_data = data.get('city', {})
        
        return {
            'location': {
                'city': city_data.get('name', 'Unknown'),
                'country': city_data.get('country', 'Unknown'),
                'coordinates': {
                    'lat': city_data.get('coord', {}).get('lat'),
                    'lon': city_data.get('coord', {}).get('lon')
                }
            },
            'forecast_days': len(formatted_days),
            'forecasts': formatted_days,
            'units': units
        }
    
    def search_city(self, query: str, limit: int = 5) -> List[Dict[str, Any]]:
        """
        Search for cities by name.
        
        Args:
            query: City name to search for
            limit: Maximum number of results
            
        Returns:
            List of matching cities with coordinates
            
        Raises:
            HTTPException: If search fails
        """
        try:
            url = f"{self.GEO_API_URL}/direct"
            params = {
                'q': query,
                'limit': limit,
                'appid': self.api_key
            }
            
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            
            # Format results
            cities = []
            for city in data:
                cities.append({
                    'name': city.get('name'),
                    'country': city.get('country'),
                    'state': city.get('state'),
                    'lat': city.get('lat'),
                    'lon': city.get('lon'),
                    'display_name': f"{city.get('name')}, {city.get('state', '')}, {city.get('country')}"
                })
            
            return cities
            
        except requests.RequestException as e:
            logger.error(f"City search failed: {str(e)}")
            raise HTTPException(
                status_code=500,
                detail=f"Failed to search for cities: {str(e)}"
            )
    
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
        params = {
            'lat': lat,
            'lon': lon
        }
        
        data = self._make_request('air_pollution', params)
        
        # Format air quality data
        aqi_list = data.get('list', [{}])
        if not aqi_list:
            return {}
        
        aqi_data = aqi_list[0]
        main = aqi_data.get('main', {})
        components = aqi_data.get('components', {})
        
        # AQI levels: 1 = Good, 2 = Fair, 3 = Moderate, 4 = Poor, 5 = Very Poor
        aqi_level = main.get('aqi', 0)
        aqi_labels = ['', 'Good', 'Fair', 'Moderate', 'Poor', 'Very Poor']
        
        return {
            'aqi': aqi_level,
            'aqi_label': aqi_labels[aqi_level] if 0 < aqi_level < len(aqi_labels) else 'Unknown',
            'components': {
                'co': components.get('co'),  # Carbon monoxide (μg/m³)
                'no': components.get('no'),  # Nitrogen monoxide (μg/m³)
                'no2': components.get('no2'),  # Nitrogen dioxide (μg/m³)
                'o3': components.get('o3'),  # Ozone (μg/m³)
                'so2': components.get('so2'),  # Sulphur dioxide (μg/m³)
                'pm2_5': components.get('pm2_5'),  # Fine particles matter (μg/m³)
                'pm10': components.get('pm10'),  # Coarse particulate matter (μg/m³)
                'nh3': components.get('nh3')  # Ammonia (μg/m³)
            },
            'timestamp': datetime.fromtimestamp(aqi_data.get('dt', 0)).isoformat()
        }


# Global client instance
_weather_client: Optional[WeatherClient] = None


def get_weather_client() -> WeatherClient:
    """Get or create the global weather client."""
    global _weather_client
    if _weather_client is None:
        _weather_client = WeatherClient()
    return _weather_client
