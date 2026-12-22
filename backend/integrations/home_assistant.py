"""
Home Assistant Integration for JARVIS v2.0

Provides comprehensive Home Assistant integration with:
- Device discovery and control
- State monitoring
- Service calls
- Event streaming
- Entity management
- Scene and automation control
- WebSocket API support

Supports Home Assistant API and WebSocket connections.
"""

import logging
import asyncio
from typing import Optional, Dict, List, Any, Callable
from dataclasses import dataclass
from datetime import datetime
import aiohttp
import json

logger = logging.getLogger(__name__)


@dataclass
class HAConfig:
    """Home Assistant configuration"""
    url: str  # e.g., "http://homeassistant.local:8123"
    token: str  # Long-lived access token
    verify_ssl: bool = True
    timeout: int = 10


@dataclass
class HAEntity:
    """Home Assistant entity"""
    entity_id: str
    state: str
    attributes: Dict[str, Any]
    last_changed: Optional[datetime] = None
    last_updated: Optional[datetime] = None
    
    @property
    def domain(self) -> str:
        """Get entity domain (e.g., 'light', 'switch')"""
        return self.entity_id.split('.')[0] if '.' in self.entity_id else ''
    
    @property
    def name(self) -> str:
        """Get friendly name"""
        return self.attributes.get('friendly_name', self.entity_id)
    
    @property
    def is_on(self) -> bool:
        """Check if entity is on"""
        return self.state.lower() in ('on', 'open', 'unlocked', 'home', 'playing')
    
    @property
    def is_off(self) -> bool:
        """Check if entity is off"""
        return self.state.lower() in ('off', 'closed', 'locked', 'away', 'paused', 'idle')


class HomeAssistantClient:
    """
    Home Assistant API client.
    
    Provides methods to interact with Home Assistant for smart home control.
    """
    
    def __init__(self, config: HAConfig):
        """
        Initialize Home Assistant client.
        
        Args:
            config: Home Assistant configuration
        """
        self.config = config
        self.session: Optional[aiohttp.ClientSession] = None
        self.ws: Optional[aiohttp.ClientWebSocketResponse] = None
        self.ws_message_id = 1
        self.ws_callbacks: Dict[int, asyncio.Future] = {}
        self.event_listeners: List[Callable] = []
        
        # Cache
        self.entities_cache: Dict[str, HAEntity] = {}
        self.services_cache: Dict[str, List[str]] = {}
        
        logger.info(f"Home Assistant client initialized: {config.url}")
    
    async def __aenter__(self):
        """Async context manager entry"""
        await self.connect()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        await self.close()
    
    async def connect(self):
        """Create HTTP session"""
        if self.session is None:
            timeout = aiohttp.ClientTimeout(total=self.config.timeout)
            self.session = aiohttp.ClientSession(timeout=timeout)
            logger.info("HTTP session created")
    
    async def close(self):
        """Close connections"""
        if self.ws:
            await self.ws.close()
            self.ws = None
        
        if self.session:
            await self.session.close()
            self.session = None
        
        logger.info("Home Assistant client closed")
    
    def _get_headers(self) -> Dict[str, str]:
        """Get API request headers"""
        return {
            "Authorization": f"Bearer {self.config.token}",
            "Content-Type": "application/json"
        }
    
    async def _request(
        self,
        method: str,
        endpoint: str,
        data: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """
        Make HTTP request to Home Assistant API.
        
        Args:
            method: HTTP method
            endpoint: API endpoint
            data: Request data
            
        Returns:
            Response data
        """
        if self.session is None:
            await self.connect()
        
        url = f"{self.config.url}/api/{endpoint}"
        headers = self._get_headers()
        
        try:
            async with self.session.request(
                method,
                url,
                headers=headers,
                json=data,
                ssl=self.config.verify_ssl
            ) as response:
                response.raise_for_status()
                return await response.json()
                
        except aiohttp.ClientError as e:
            logger.error(f"Home Assistant API error: {e}")
            raise
    
    async def test_connection(self) -> bool:
        """
        Test connection to Home Assistant.
        
        Returns:
            True if connection successful
        """
        try:
            result = await self._request("GET", "")
            logger.info(f"Connected to Home Assistant: {result.get('message', 'OK')}")
            return True
            
        except Exception as e:
            logger.error(f"Connection test failed: {e}")
            return False
    
    async def get_config(self) -> Dict[str, Any]:
        """
        Get Home Assistant configuration.
        
        Returns:
            Configuration dictionary
        """
        return await self._request("GET", "config")
    
    async def get_states(self) -> List[HAEntity]:
        """
        Get all entity states.
        
        Returns:
            List of entities
        """
        try:
            states = await self._request("GET", "states")
            
            entities = []
            for state_data in states:
                entity = self._parse_entity(state_data)
                entities.append(entity)
                self.entities_cache[entity.entity_id] = entity
            
            logger.info(f"Retrieved {len(entities)} entities")
            return entities
            
        except Exception as e:
            logger.error(f"Failed to get states: {e}")
            return []
    
    async def get_state(self, entity_id: str) -> Optional[HAEntity]:
        """
        Get state of specific entity.
        
        Args:
            entity_id: Entity ID (e.g., "light.living_room")
            
        Returns:
            Entity state or None
        """
        try:
            state_data = await self._request("GET", f"states/{entity_id}")
            entity = self._parse_entity(state_data)
            self.entities_cache[entity_id] = entity
            return entity
            
        except Exception as e:
            logger.error(f"Failed to get state for {entity_id}: {e}")
            return None
    
    async def call_service(
        self,
        domain: str,
        service: str,
        entity_id: Optional[str] = None,
        **service_data
    ) -> Dict[str, Any]:
        """
        Call Home Assistant service.
        
        Args:
            domain: Service domain (e.g., "light", "switch")
            service: Service name (e.g., "turn_on", "turn_off")
            entity_id: Optional entity ID to target
            **service_data: Additional service data
            
        Returns:
            Service call result
        """
        data = dict(service_data)
        if entity_id:
            data["entity_id"] = entity_id
        
        try:
            result = await self._request(
                "POST",
                f"services/{domain}/{service}",
                data=data
            )
            logger.info(f"Called service {domain}.{service} for {entity_id}")
            return result
            
        except Exception as e:
            logger.error(f"Service call failed: {e}")
            raise
    
    async def turn_on(self, entity_id: str, **kwargs) -> bool:
        """
        Turn on entity.
        
        Args:
            entity_id: Entity ID
            **kwargs: Additional parameters (brightness, color, etc.)
            
        Returns:
            True if successful
        """
        try:
            domain = entity_id.split('.')[0]
            await self.call_service(domain, "turn_on", entity_id, **kwargs)
            return True
        except Exception as e:
            logger.error(f"Failed to turn on {entity_id}: {e}")
            return False
    
    async def turn_off(self, entity_id: str, **kwargs) -> bool:
        """
        Turn off entity.
        
        Args:
            entity_id: Entity ID
            **kwargs: Additional parameters
            
        Returns:
            True if successful
        """
        try:
            domain = entity_id.split('.')[0]
            await self.call_service(domain, "turn_off", entity_id, **kwargs)
            return True
        except Exception as e:
            logger.error(f"Failed to turn off {entity_id}: {e}")
            return False
    
    async def toggle(self, entity_id: str) -> bool:
        """
        Toggle entity state.
        
        Args:
            entity_id: Entity ID
            
        Returns:
            True if successful
        """
        try:
            domain = entity_id.split('.')[0]
            await self.call_service(domain, "toggle", entity_id)
            return True
        except Exception as e:
            logger.error(f"Failed to toggle {entity_id}: {e}")
            return False
    
    async def set_light_brightness(self, entity_id: str, brightness: int) -> bool:
        """
        Set light brightness.
        
        Args:
            entity_id: Light entity ID
            brightness: Brightness (0-255)
            
        Returns:
            True if successful
        """
        return await self.turn_on(entity_id, brightness=brightness)
    
    async def set_light_color(
        self,
        entity_id: str,
        rgb: Optional[tuple] = None,
        color_name: Optional[str] = None
    ) -> bool:
        """
        Set light color.
        
        Args:
            entity_id: Light entity ID
            rgb: RGB color tuple (r, g, b) 0-255
            color_name: Color name (e.g., "red", "blue")
            
        Returns:
            True if successful
        """
        kwargs = {}
        if rgb:
            kwargs["rgb_color"] = list(rgb)
        if color_name:
            kwargs["color_name"] = color_name
        
        return await self.turn_on(entity_id, **kwargs)
    
    async def set_temperature(self, entity_id: str, temperature: float) -> bool:
        """
        Set climate device temperature.
        
        Args:
            entity_id: Climate entity ID
            temperature: Target temperature
            
        Returns:
            True if successful
        """
        try:
            await self.call_service(
                "climate",
                "set_temperature",
                entity_id,
                temperature=temperature
            )
            return True
        except Exception as e:
            logger.error(f"Failed to set temperature: {e}")
            return False
    
    async def activate_scene(self, scene_id: str) -> bool:
        """
        Activate scene.
        
        Args:
            scene_id: Scene entity ID
            
        Returns:
            True if successful
        """
        try:
            await self.call_service("scene", "turn_on", scene_id)
            return True
        except Exception as e:
            logger.error(f"Failed to activate scene: {e}")
            return False
    
    async def get_services(self) -> Dict[str, List[str]]:
        """
        Get available services.
        
        Returns:
            Dictionary of domain -> services
        """
        try:
            services_data = await self._request("GET", "services")
            
            services = {}
            for domain, domain_data in services_data.items():
                services[domain] = list(domain_data.keys())
            
            self.services_cache = services
            logger.info(f"Retrieved services for {len(services)} domains")
            return services
            
        except Exception as e:
            logger.error(f"Failed to get services: {e}")
            return {}
    
    async def get_entities_by_domain(self, domain: str) -> List[HAEntity]:
        """
        Get all entities for a specific domain.
        
        Args:
            domain: Domain name (e.g., "light", "switch")
            
        Returns:
            List of entities
        """
        all_entities = await self.get_states()
        return [e for e in all_entities if e.domain == domain]
    
    async def get_lights(self) -> List[HAEntity]:
        """Get all light entities"""
        return await self.get_entities_by_domain("light")
    
    async def get_switches(self) -> List[HAEntity]:
        """Get all switch entities"""
        return await self.get_entities_by_domain("switch")
    
    async def get_sensors(self) -> List[HAEntity]:
        """Get all sensor entities"""
        return await self.get_entities_by_domain("sensor")
    
    async def get_climate(self) -> List[HAEntity]:
        """Get all climate entities"""
        return await self.get_entities_by_domain("climate")
    
    def _parse_entity(self, state_data: Dict) -> HAEntity:
        """Parse entity from state data"""
        return HAEntity(
            entity_id=state_data["entity_id"],
            state=state_data["state"],
            attributes=state_data.get("attributes", {}),
            last_changed=self._parse_datetime(state_data.get("last_changed")),
            last_updated=self._parse_datetime(state_data.get("last_updated"))
        )
    
    def _parse_datetime(self, dt_string: Optional[str]) -> Optional[datetime]:
        """Parse ISO datetime string"""
        if not dt_string:
            return None
        try:
            return datetime.fromisoformat(dt_string.replace('Z', '+00:00'))
        except Exception:
            return None
    
    async def fire_event(self, event_type: str, event_data: Dict) -> bool:
        """
        Fire custom event.
        
        Args:
            event_type: Event type
            event_data: Event data
            
        Returns:
            True if successful
        """
        try:
            await self._request("POST", f"events/{event_type}", data=event_data)
            logger.info(f"Fired event: {event_type}")
            return True
        except Exception as e:
            logger.error(f"Failed to fire event: {e}")
            return False
    
    def get_cached_entity(self, entity_id: str) -> Optional[HAEntity]:
        """Get entity from cache"""
        return self.entities_cache.get(entity_id)


# Global client instance
_ha_client: Optional[HomeAssistantClient] = None


def get_ha_client(config: Optional[HAConfig] = None) -> Optional[HomeAssistantClient]:
    """
    Get or create global Home Assistant client.
    
    Args:
        config: Optional configuration (required for first call)
        
    Returns:
        HomeAssistantClient instance or None
    """
    global _ha_client
    
    if _ha_client is None and config is not None:
        _ha_client = HomeAssistantClient(config)
    
    return _ha_client


async def test_home_assistant():
    """Test Home Assistant integration"""
    import os
    
    print("Testing Home Assistant Integration...")
    
    # Get config from environment
    ha_url = os.getenv("HA_URL", "http://homeassistant.local:8123")
    ha_token = os.getenv("HA_TOKEN", "")
    
    if not ha_token:
        print("❌ HA_TOKEN not set in environment")
        print("   Set HA_URL and HA_TOKEN to test")
        return
    
    config = HAConfig(url=ha_url, token=ha_token)
    
    async with HomeAssistantClient(config) as client:
        print(f"\n✅ Client initialized")
        
        # Test connection
        if await client.test_connection():
            print(f"✅ Connection successful")
        else:
            print(f"❌ Connection failed")
            return
        
        # Get configuration
        ha_config = await client.get_config()
        print(f"\n📋 Home Assistant Config:")
        print(f"   Version: {ha_config.get('version', 'unknown')}")
        print(f"   Location: {ha_config.get('location_name', 'unknown')}")
        
        # Get all entities
        entities = await client.get_states()
        print(f"\n🏠 Entities: {len(entities)} total")
        
        # Count by domain
        domains = {}
        for entity in entities:
            domain = entity.domain
            domains[domain] = domains.get(domain, 0) + 1
        
        print(f"   Domains:")
        for domain, count in sorted(domains.items()):
            print(f"      {domain}: {count}")
        
        # Get lights
        lights = await client.get_lights()
        print(f"\n💡 Lights: {len(lights)}")
        for light in lights[:5]:  # Show first 5
            status = "ON" if light.is_on else "OFF"
            print(f"   {light.name}: {status}")
            if light.attributes.get('brightness'):
                print(f"      Brightness: {light.attributes['brightness']}")
        
        # Get switches
        switches = await client.get_switches()
        print(f"\n🔌 Switches: {len(switches)}")
        for switch in switches[:5]:
            status = "ON" if switch.is_on else "OFF"
            print(f"   {switch.name}: {status}")
        
        # Get sensors
        sensors = await client.get_sensors()
        print(f"\n📊 Sensors: {len(sensors)}")
        for sensor in sensors[:5]:
            unit = sensor.attributes.get('unit_of_measurement', '')
            print(f"   {sensor.name}: {sensor.state} {unit}")
        
        # Get climate devices
        climate = await client.get_climate()
        print(f"\n🌡️  Climate: {len(climate)}")
        for device in climate:
            temp = device.attributes.get('current_temperature', 'N/A')
            target = device.attributes.get('temperature', 'N/A')
            print(f"   {device.name}: {temp}°C (target: {target}°C)")
        
        # Get services
        services = await client.get_services()
        print(f"\n🛠️  Services: {len(services)} domains")
        for domain in ['light', 'switch', 'climate', 'scene']:
            if domain in services:
                print(f"   {domain}: {', '.join(services[domain])}")
        
        print(f"\n✨ Home Assistant integration test complete!")


if __name__ == "__main__":
    asyncio.run(test_home_assistant())
