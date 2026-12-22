"""
Smart Home Control Skill for JARVIS v2.0

Provides natural language control for smart home devices via:
- Home Assistant integration
- MQTT device control
- Scene activation
- Room-based control
- Device groups
- Automation triggers

Supports lights, switches, climate, locks, covers, and more.
"""

import logging
import asyncio
from typing import Optional, Dict, List, Any
import re

logger = logging.getLogger(__name__)


class SmartHomeSkill:
    """
    Smart home device control skill.
    
    Provides natural language interface for controlling smart home devices.
    """
    
    def __init__(self, ha_client=None, mqtt_client=None):
        """
        Initialize smart home skill.
        
        Args:
            ha_client: Optional Home Assistant client
            mqtt_client: Optional MQTT client
        """
        self.ha_client = ha_client
        self.mqtt_client = mqtt_client
        
        # Device aliases for natural language
        self.room_aliases = {
            "living room": ["living_room", "lounge", "front_room"],
            "bedroom": ["bed_room", "master_bedroom", "sleeping_room"],
            "kitchen": ["cook_room"],
            "bathroom": ["bath_room", "washroom"],
            "office": ["study", "work_room"],
            "garage": ["car_port"],
        }
        
        # Device type aliases
        self.device_aliases = {
            "light": ["lights", "lamp", "lamps", "bulb", "bulbs"],
            "switch": ["switches", "outlet", "outlets", "plug", "plugs"],
            "fan": ["fans", "ceiling_fan"],
            "thermostat": ["temperature", "heating", "cooling", "hvac"],
            "lock": ["locks", "door_lock"],
            "cover": ["blinds", "shades", "curtains", "garage_door"],
        }
        
        # State aliases
        self.state_aliases = {
            "on": ["turn on", "switch on", "enable", "activate", "open"],
            "off": ["turn off", "switch off", "disable", "deactivate", "close"],
            "toggle": ["flip", "switch"],
        }
        
        # Color names to RGB
        self.colors = {
            "red": (255, 0, 0),
            "green": (0, 255, 0),
            "blue": (0, 0, 255),
            "white": (255, 255, 255),
            "yellow": (255, 255, 0),
            "purple": (128, 0, 128),
            "orange": (255, 165, 0),
            "pink": (255, 192, 203),
            "warm white": (255, 220, 180),
            "cool white": (200, 230, 255),
        }
        
        logger.info("Smart home skill initialized")
    
    async def process_command(self, command: str) -> Dict[str, Any]:
        """
        Process natural language smart home command.
        
        Args:
            command: Natural language command
            
        Returns:
            Result dictionary with success, message, and details
        """
        command = command.lower().strip()
        
        # Parse command
        parsed = self._parse_command(command)
        
        if not parsed:
            return {
                "success": False,
                "message": "I didn't understand that command. Try 'turn on living room lights' or 'set bedroom temperature to 72'."
            }
        
        # Execute command based on type
        action = parsed.get("action")
        
        try:
            if action in ("on", "off", "toggle"):
                return await self._control_device(parsed)
            elif action == "brightness":
                return await self._set_brightness(parsed)
            elif action == "color":
                return await self._set_color(parsed)
            elif action == "temperature":
                return await self._set_temperature(parsed)
            elif action == "scene":
                return await self._activate_scene(parsed)
            elif action == "status":
                return await self._get_status(parsed)
            else:
                return {
                    "success": False,
                    "message": f"Unknown action: {action}"
                }
                
        except Exception as e:
            logger.error(f"Error executing command: {e}")
            return {
                "success": False,
                "message": f"Error: {str(e)}"
            }
    
    def _parse_command(self, command: str) -> Optional[Dict[str, Any]]:
        """
        Parse natural language command.
        
        Args:
            command: Command string
            
        Returns:
            Parsed command dictionary or None
        """
        result = {}
        
        # Detect action
        if any(word in command for word in ["turn on", "switch on", "open", "unlock"]):
            result["action"] = "on"
        elif any(word in command for word in ["turn off", "switch off", "close", "lock"]):
            result["action"] = "off"
        elif "toggle" in command or "flip" in command:
            result["action"] = "toggle"
        elif "brightness" in command or "dim" in command or "brighten" in command:
            result["action"] = "brightness"
        elif "color" in command or "colour" in command:
            result["action"] = "color"
        elif "temperature" in command or "thermostat" in command or "heating" in command:
            result["action"] = "temperature"
        elif "scene" in command or "activate" in command:
            result["action"] = "scene"
        elif "status" in command or "state" in command:
            result["action"] = "status"
        else:
            # Default to "on" if no explicit action
            result["action"] = "on"
        
        # Detect room
        for room, aliases in self.room_aliases.items():
            if room in command or any(alias in command for alias in aliases):
                result["room"] = room
                break
        
        # Detect device type
        for device_type, aliases in self.device_aliases.items():
            if device_type in command or any(alias in command for alias in aliases):
                result["device_type"] = device_type
                break
        
        # Extract specific device name
        # Look for quoted names or capitalized words
        quoted = re.findall(r'"([^"]+)"', command)
        if quoted:
            result["device_name"] = quoted[0]
        
        # Extract brightness value (0-100 or 0-255)
        brightness_match = re.search(r'(\d+)\s*%?', command)
        if brightness_match and result.get("action") == "brightness":
            value = int(brightness_match.group(1))
            # Convert 0-100 to 0-255 if needed
            result["brightness"] = min(255, value * 2.55 if value <= 100 else value)
        
        # Extract temperature value
        temp_match = re.search(r'(\d+)\s*degrees?', command, re.IGNORECASE)
        if temp_match and result.get("action") == "temperature":
            result["temperature"] = float(temp_match.group(1))
        
        # Extract color
        for color_name, rgb in self.colors.items():
            if color_name in command:
                result["color"] = rgb
                result["color_name"] = color_name
                break
        
        # Extract scene name
        if result.get("action") == "scene":
            # Everything after "scene" or "activate"
            scene_match = re.search(r'(?:scene|activate)\s+(.+)', command)
            if scene_match:
                result["scene_name"] = scene_match.group(1).strip()
        
        # Must have at least action and (room or device_type or device_name)
        if result.get("action") and (result.get("room") or result.get("device_type") or result.get("device_name")):
            return result
        
        return None
    
    async def _control_device(self, parsed: Dict) -> Dict[str, Any]:
        """Control device on/off/toggle"""
        if not self.ha_client:
            return {"success": False, "message": "Home Assistant not configured"}
        
        action = parsed["action"]
        room = parsed.get("room")
        device_type = parsed.get("device_type", "light")
        device_name = parsed.get("device_name")
        
        # Find matching entities
        entities = await self._find_entities(room, device_type, device_name)
        
        if not entities:
            return {
                "success": False,
                "message": f"No {device_type}s found" + (f" in {room}" if room else "")
            }
        
        # Control each entity
        results = []
        for entity in entities:
            if action == "on":
                success = await self.ha_client.turn_on(entity.entity_id)
            elif action == "off":
                success = await self.ha_client.turn_off(entity.entity_id)
            else:  # toggle
                success = await self.ha_client.toggle(entity.entity_id)
            
            results.append((entity.name, success))
        
        # Build response
        successful = [name for name, success in results if success]
        failed = [name for name, success in results if not success]
        
        message_parts = []
        if successful:
            action_word = "turned " + action if action != "toggle" else "toggled"
            message_parts.append(f"{action_word.capitalize()} {len(successful)} device(s): {', '.join(successful)}")
        
        if failed:
            message_parts.append(f"Failed: {', '.join(failed)}")
        
        return {
            "success": len(successful) > 0,
            "message": ". ".join(message_parts),
            "affected_devices": successful,
            "failed_devices": failed
        }
    
    async def _set_brightness(self, parsed: Dict) -> Dict[str, Any]:
        """Set device brightness"""
        if not self.ha_client:
            return {"success": False, "message": "Home Assistant not configured"}
        
        brightness = parsed.get("brightness", 128)
        room = parsed.get("room")
        device_name = parsed.get("device_name")
        
        # Find lights
        entities = await self._find_entities(room, "light", device_name)
        
        if not entities:
            return {"success": False, "message": "No lights found"}
        
        # Set brightness
        results = []
        for entity in entities:
            success = await self.ha_client.set_light_brightness(entity.entity_id, int(brightness))
            results.append((entity.name, success))
        
        successful = [name for name, success in results if success]
        
        return {
            "success": len(successful) > 0,
            "message": f"Set brightness to {int(brightness)} for: {', '.join(successful)}",
            "affected_devices": successful
        }
    
    async def _set_color(self, parsed: Dict) -> Dict[str, Any]:
        """Set light color"""
        if not self.ha_client:
            return {"success": False, "message": "Home Assistant not configured"}
        
        color = parsed.get("color")
        color_name = parsed.get("color_name", "unknown")
        room = parsed.get("room")
        device_name = parsed.get("device_name")
        
        if not color:
            return {"success": False, "message": "No color specified"}
        
        # Find lights
        entities = await self._find_entities(room, "light", device_name)
        
        if not entities:
            return {"success": False, "message": "No lights found"}
        
        # Set color
        results = []
        for entity in entities:
            success = await self.ha_client.set_light_color(entity.entity_id, rgb=color)
            results.append((entity.name, success))
        
        successful = [name for name, success in results if success]
        
        return {
            "success": len(successful) > 0,
            "message": f"Set color to {color_name} for: {', '.join(successful)}",
            "affected_devices": successful
        }
    
    async def _set_temperature(self, parsed: Dict) -> Dict[str, Any]:
        """Set thermostat temperature"""
        if not self.ha_client:
            return {"success": False, "message": "Home Assistant not configured"}
        
        temperature = parsed.get("temperature")
        room = parsed.get("room")
        
        if temperature is None:
            return {"success": False, "message": "No temperature specified"}
        
        # Find climate devices
        entities = await self._find_entities(room, "climate", None)
        
        if not entities:
            return {"success": False, "message": "No thermostats found"}
        
        # Set temperature
        results = []
        for entity in entities:
            success = await self.ha_client.set_temperature(entity.entity_id, temperature)
            results.append((entity.name, success))
        
        successful = [name for name, success in results if success]
        
        return {
            "success": len(successful) > 0,
            "message": f"Set temperature to {temperature}° for: {', '.join(successful)}",
            "affected_devices": successful
        }
    
    async def _activate_scene(self, parsed: Dict) -> Dict[str, Any]:
        """Activate scene"""
        if not self.ha_client:
            return {"success": False, "message": "Home Assistant not configured"}
        
        scene_name = parsed.get("scene_name")
        
        if not scene_name:
            return {"success": False, "message": "No scene name specified"}
        
        # Try to find scene
        entities = await self.ha_client.get_entities_by_domain("scene")
        
        # Match scene name
        scene = None
        for entity in entities:
            if scene_name.lower() in entity.name.lower():
                scene = entity
                break
        
        if not scene:
            return {"success": False, "message": f"Scene '{scene_name}' not found"}
        
        # Activate scene
        success = await self.ha_client.activate_scene(scene.entity_id)
        
        return {
            "success": success,
            "message": f"Activated scene: {scene.name}" if success else f"Failed to activate scene: {scene.name}",
            "scene": scene.name
        }
    
    async def _get_status(self, parsed: Dict) -> Dict[str, Any]:
        """Get device status"""
        if not self.ha_client:
            return {"success": False, "message": "Home Assistant not configured"}
        
        room = parsed.get("room")
        device_type = parsed.get("device_type")
        device_name = parsed.get("device_name")
        
        # Find entities
        entities = await self._find_entities(room, device_type, device_name)
        
        if not entities:
            return {"success": False, "message": "No devices found"}
        
        # Get status of each
        status_lines = []
        for entity in entities:
            state = "on" if entity.is_on else "off"
            status_lines.append(f"{entity.name}: {state}")
            
            # Add extra details for specific types
            if entity.domain == "light" and entity.attributes.get("brightness"):
                brightness = int(entity.attributes["brightness"] / 255 * 100)
                status_lines[-1] += f" ({brightness}%)"
            elif entity.domain == "climate":
                temp = entity.attributes.get("current_temperature", "N/A")
                status_lines[-1] += f" ({temp}°)"
        
        return {
            "success": True,
            "message": "\n".join(status_lines),
            "devices": [{"name": e.name, "state": "on" if e.is_on else "off"} for e in entities]
        }
    
    async def _find_entities(
        self,
        room: Optional[str],
        device_type: Optional[str],
        device_name: Optional[str]
    ) -> List:
        """
        Find matching entities.
        
        Args:
            room: Room name
            device_type: Device type (light, switch, etc.)
            device_name: Specific device name
            
        Returns:
            List of matching entities
        """
        if not self.ha_client:
            return []
        
        # Get all entities of type
        if device_type:
            all_entities = await self.ha_client.get_entities_by_domain(device_type)
        else:
            all_entities = await self.ha_client.get_states()
        
        matches = []
        
        for entity in all_entities:
            # Skip unavailable entities
            if entity.state == "unavailable":
                continue
            
            # Match device name if specified
            if device_name:
                if device_name.lower() in entity.name.lower():
                    matches.append(entity)
                continue
            
            # Match room if specified
            if room:
                # Check if room name is in entity name or ID
                room_normalized = room.replace(" ", "_")
                if (room in entity.name.lower() or 
                    room_normalized in entity.entity_id.lower()):
                    matches.append(entity)
                continue
            
            # No filters - add all
            matches.append(entity)
        
        return matches
    
    def get_help(self) -> str:
        """Get help text for smart home commands"""
        return """
Smart Home Control Commands:

Device Control:
  - Turn on/off [room] [device type]
    Examples: "turn on living room lights", "turn off bedroom fan"
  
  - Toggle [room] [device type]
    Example: "toggle kitchen lights"

Brightness:
  - Set [room] [device] brightness to [0-100]
    Example: "set bedroom lights brightness to 50"
  - Dim/brighten [room] lights
    Example: "dim living room lights"

Color:
  - Set [room] lights to [color]
    Example: "set bedroom lights to blue"
  - Available colors: red, green, blue, white, yellow, purple, orange, pink

Temperature:
  - Set [room] temperature to [degrees]
    Example: "set bedroom temperature to 72 degrees"

Scenes:
  - Activate scene [name]
    Example: "activate scene movie night"

Status:
  - What's the status of [room] [devices]
    Example: "what's the status of living room lights"

Supported Devices: lights, switches, fans, thermostats, locks, covers
Supported Rooms: living room, bedroom, kitchen, bathroom, office, garage
""".strip()


# Example usage
async def test_smart_home_skill():
    """Test smart home skill"""
    print("Testing Smart Home Skill...")
    
    # This would normally use real Home Assistant client
    skill = SmartHomeSkill()
    
    # Test command parsing
    test_commands = [
        "turn on living room lights",
        "set bedroom brightness to 50",
        "turn off kitchen fan",
        "set living room lights to blue",
        "set bedroom temperature to 72 degrees",
        "activate scene movie night",
        "what's the status of living room lights",
    ]
    
    print("\n📝 Testing command parsing:")
    for cmd in test_commands:
        parsed = skill._parse_command(cmd)
        print(f"\n   '{cmd}'")
        print(f"   → {parsed}")
    
    print(f"\n✅ Smart home skill test complete!")
    print(f"\n{skill.get_help()}")


if __name__ == "__main__":
    asyncio.run(test_smart_home_skill())
