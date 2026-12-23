"""
Weather API Routes for JARVIS v2.0

Weather data and forecast endpoints using OpenWeatherMap API.

Commit 83: OpenWeatherMap API client
Commit 84: Weather skill with forecasts and alerts
"""

from fastapi import APIRouter, HTTPException, Query, Depends
from typing import Optional
import logging

from ..integrations.weather_client import get_weather_client
from ..auth.jwt_handler import get_current_user
from ..database.models import User

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/weather", tags=["Weather"])


@router.get("/current")
async def get_current_weather(
    city: Optional[str] = Query(None, description="City name"),
    lat: Optional[float] = Query(None, description="Latitude"),
    lon: Optional[float] = Query(None, description="Longitude"),
    country_code: Optional[str] = Query(None, description="2-letter country code (ISO 3166)"),
    units: str = Query("metric", description="Units: metric, imperial, or standard"),
    current_user: User = Depends(get_current_user)
):
    """
    Get current weather conditions for a location.
    
    Provide either city name or lat/lon coordinates.
    Units: metric (Celsius), imperial (Fahrenheit), standard (Kelvin)
    """
    try:
        client = get_weather_client()
        
        weather = client.get_current_weather(
            city=city,
            lat=lat,
            lon=lon,
            country_code=country_code,
            units=units
        )
        
        return {
            "success": True,
            "weather": weather,
            "user_id": current_user.id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get current weather: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get current weather: {str(e)}")


@router.get("/forecast")
async def get_weather_forecast(
    city: Optional[str] = Query(None, description="City name"),
    lat: Optional[float] = Query(None, description="Latitude"),
    lon: Optional[float] = Query(None, description="Longitude"),
    country_code: Optional[str] = Query(None, description="2-letter country code (ISO 3166)"),
    units: str = Query("metric", description="Units: metric, imperial, or standard"),
    days: int = Query(5, description="Number of days to forecast (1-5)"),
    current_user: User = Depends(get_current_user)
):
    """
    Get weather forecast for a location (up to 5 days).
    
    Provide either city name or lat/lon coordinates.
    Units: metric (Celsius), imperial (Fahrenheit), standard (Kelvin)
    """
    try:
        client = get_weather_client()
        
        forecast = client.get_forecast(
            city=city,
            lat=lat,
            lon=lon,
            country_code=country_code,
            units=units,
            days=days
        )
        
        return {
            "success": True,
            "forecast": forecast,
            "user_id": current_user.id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get weather forecast: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get weather forecast: {str(e)}")


@router.get("/alerts")
async def get_weather_alerts(
    lat: float = Query(..., description="Latitude"),
    lon: float = Query(..., description="Longitude"),
    current_user: User = Depends(get_current_user)
):
    """
    Get weather alerts for a location.
    
    Note: Weather alerts require One Call API 3.0 (paid tier).
    """
    try:
        client = get_weather_client()
        
        alerts = client.get_weather_alerts(lat, lon)
        
        return {
            "success": True,
            "alerts": alerts,
            "count": len(alerts),
            "message": "Weather alerts require One Call API 3.0 (paid tier)" if not alerts else None,
            "user_id": current_user.id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get weather alerts: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get weather alerts: {str(e)}")


@router.get("/search")
async def search_cities(
    query: str = Query(..., description="City name to search for"),
    limit: int = Query(5, description="Maximum number of results"),
    current_user: User = Depends(get_current_user)
):
    """
    Search for cities by name.
    
    Returns list of matching cities with coordinates.
    """
    try:
        client = get_weather_client()
        
        cities = client.search_city(query, limit)
        
        return {
            "success": True,
            "cities": cities,
            "count": len(cities),
            "query": query,
            "user_id": current_user.id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to search cities: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to search cities: {str(e)}")


@router.get("/air-quality")
async def get_air_quality(
    lat: float = Query(..., description="Latitude"),
    lon: float = Query(..., description="Longitude"),
    current_user: User = Depends(get_current_user)
):
    """
    Get air quality data for a location.
    """
    try:
        client = get_weather_client()
        
        air_quality = client.get_air_quality(lat, lon)
        
        return {
            "success": True,
            "air_quality": air_quality,
            "user_id": current_user.id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get air quality: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get air quality: {str(e)}")


@router.get("/info")
async def get_weather_info(
    current_user: User = Depends(get_current_user)
):
    """
    Get information about weather integration.
    """
    client = get_weather_client()
    
    return {
        "integration": "OpenWeatherMap",
        "version": "2.5",
        "configured": client.is_configured(),
        "user_id": current_user.id,
        "features": [
            "Current weather conditions",
            "5-day weather forecast with 3-hour intervals",
            "Air quality index (AQI)",
            "City geocoding and search",
            "Temperature, humidity, wind, pressure data",
            "Weather descriptions and icons",
            "Multiple unit systems (metric, imperial, standard)",
            "Sunrise/sunset times"
        ],
        "setup_instructions": {
            "1": "Go to OpenWeatherMap: https://openweathermap.org/api",
            "2": "Sign up for a free account",
            "3": "Get your API key from the dashboard",
            "4": "Copy API key to .env file as OPENWEATHERMAP_API_KEY",
            "5": "Restart JARVIS backend",
            "6": "API key activation may take a few hours"
        },
        "required_env_vars": {
            "OPENWEATHERMAP_API_KEY": "Your OpenWeatherMap API key"
        },
        "api_endpoints": {
            "current": "GET /weather/current - Get current weather",
            "forecast": "GET /weather/forecast - Get weather forecast",
            "alerts": "GET /weather/alerts - Get weather alerts (paid tier)",
            "search": "GET /weather/search - Search for cities",
            "air_quality": "GET /weather/air-quality - Get air quality data",
            "info": "GET /weather/info - Integration info"
        },
        "free_tier_limits": {
            "calls_per_minute": 60,
            "calls_per_month": 1000000,
            "forecast_days": 5,
            "forecast_interval": "3 hours"
        },
        "note": "Weather alerts require One Call API 3.0 subscription"
    }
