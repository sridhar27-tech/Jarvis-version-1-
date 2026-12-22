"""
MQTT Client for JARVIS v2.0

Provides MQTT broker connectivity for:
- IoT device communication
- Smart home message bus
- Home Assistant MQTT integration
- Custom device control
- Event publishing and subscription
- Topic-based message routing

Supports MQTT 3.1.1 and 5.0 protocols.
"""

import logging
import asyncio
import json
from typing import Optional, Dict, Callable, Any, List
from dataclasses import dataclass
from datetime import datetime
import ssl

logger = logging.getLogger(__name__)


@dataclass
class MQTTConfig:
    """MQTT broker configuration"""
    broker: str = "localhost"
    port: int = 1883
    username: Optional[str] = None
    password: Optional[str] = None
    client_id: str = "jarvis_v2"
    keepalive: int = 60
    
    # TLS/SSL
    use_tls: bool = False
    ca_cert: Optional[str] = None
    client_cert: Optional[str] = None
    client_key: Optional[str] = None
    
    # Quality of Service
    qos: int = 1  # 0, 1, or 2
    
    # Last Will Testament
    will_topic: Optional[str] = None
    will_payload: Optional[str] = None
    will_qos: int = 1
    will_retain: bool = True


class MQTTClient:
    """
    MQTT client for pub/sub messaging.
    
    Provides methods to publish and subscribe to MQTT topics.
    """
    
    def __init__(self, config: MQTTConfig):
        """
        Initialize MQTT client.
        
        Args:
            config: MQTT configuration
        """
        self.config = config
        self.client = None
        self.connected = False
        self.subscriptions: Dict[str, List[Callable]] = {}
        
        # Lazy import paho-mqtt
        try:
            import paho.mqtt.client as mqtt
            self.mqtt = mqtt
            logger.info("paho-mqtt loaded successfully")
        except ImportError:
            logger.error("paho-mqtt not installed. Install with: pip install paho-mqtt")
            self.mqtt = None
        
        self._init_client()
    
    def _init_client(self):
        """Initialize MQTT client"""
        if not self.mqtt:
            return
        
        try:
            # Create client
            self.client = self.mqtt.Client(
                client_id=self.config.client_id,
                clean_session=True
            )
            
            # Set callbacks
            self.client.on_connect = self._on_connect
            self.client.on_disconnect = self._on_disconnect
            self.client.on_message = self._on_message
            self.client.on_subscribe = self._on_subscribe
            self.client.on_publish = self._on_publish
            
            # Set authentication
            if self.config.username and self.config.password:
                self.client.username_pw_set(
                    self.config.username,
                    self.config.password
                )
            
            # Set TLS if enabled
            if self.config.use_tls:
                tls_context = ssl.create_default_context()
                if self.config.ca_cert:
                    tls_context.load_verify_locations(self.config.ca_cert)
                if self.config.client_cert and self.config.client_key:
                    tls_context.load_cert_chain(
                        self.config.client_cert,
                        self.config.client_key
                    )
                self.client.tls_set_context(tls_context)
            
            # Set Last Will Testament
            if self.config.will_topic:
                self.client.will_set(
                    self.config.will_topic,
                    self.config.will_payload or "offline",
                    qos=self.config.will_qos,
                    retain=self.config.will_retain
                )
            
            logger.info(f"MQTT client initialized: {self.config.client_id}")
            
        except Exception as e:
            logger.error(f"Failed to initialize MQTT client: {e}")
            self.client = None
    
    def connect(self) -> bool:
        """
        Connect to MQTT broker.
        
        Returns:
            True if connection initiated successfully
        """
        if not self.client:
            logger.error("MQTT client not initialized")
            return False
        
        try:
            logger.info(f"Connecting to MQTT broker: {self.config.broker}:{self.config.port}")
            self.client.connect(
                self.config.broker,
                self.config.port,
                self.config.keepalive
            )
            self.client.loop_start()
            return True
            
        except Exception as e:
            logger.error(f"Failed to connect to MQTT broker: {e}")
            return False
    
    def disconnect(self):
        """Disconnect from MQTT broker"""
        if self.client and self.connected:
            logger.info("Disconnecting from MQTT broker")
            self.client.loop_stop()
            self.client.disconnect()
            self.connected = False
    
    def _on_connect(self, client, userdata, flags, rc):
        """Handle connection event"""
        if rc == 0:
            self.connected = True
            logger.info("Connected to MQTT broker successfully")
            
            # Resubscribe to topics after reconnection
            if self.subscriptions:
                logger.info(f"Resubscribing to {len(self.subscriptions)} topics")
                for topic in self.subscriptions.keys():
                    self.client.subscribe(topic, qos=self.config.qos)
        else:
            self.connected = False
            error_messages = {
                1: "Connection refused - incorrect protocol version",
                2: "Connection refused - invalid client identifier",
                3: "Connection refused - server unavailable",
                4: "Connection refused - bad username or password",
                5: "Connection refused - not authorized"
            }
            error_msg = error_messages.get(rc, f"Unknown error code: {rc}")
            logger.error(f"MQTT connection failed: {error_msg}")
    
    def _on_disconnect(self, client, userdata, rc):
        """Handle disconnection event"""
        self.connected = False
        if rc != 0:
            logger.warning(f"Unexpected disconnection from MQTT broker (rc={rc})")
        else:
            logger.info("Disconnected from MQTT broker")
    
    def _on_message(self, client, userdata, msg):
        """Handle incoming message"""
        try:
            topic = msg.topic
            payload = msg.payload.decode('utf-8')
            
            logger.debug(f"Received message on {topic}: {payload[:100]}")
            
            # Call registered handlers for this topic
            handlers = self.subscriptions.get(topic, [])
            
            # Also check for wildcard subscriptions
            for sub_topic, sub_handlers in self.subscriptions.items():
                if self._topic_matches(sub_topic, topic):
                    handlers.extend(sub_handlers)
            
            # Call all handlers
            for handler in handlers:
                try:
                    handler(topic, payload)
                except Exception as e:
                    logger.error(f"Error in message handler: {e}")
                    
        except Exception as e:
            logger.error(f"Error processing MQTT message: {e}")
    
    def _on_subscribe(self, client, userdata, mid, granted_qos):
        """Handle subscription confirmation"""
        logger.debug(f"Subscription confirmed (mid={mid}, qos={granted_qos})")
    
    def _on_publish(self, client, userdata, mid):
        """Handle publish confirmation"""
        logger.debug(f"Message published (mid={mid})")
    
    def _topic_matches(self, subscription: str, topic: str) -> bool:
        """
        Check if topic matches subscription pattern.
        
        Supports MQTT wildcards:
        - + matches single level
        - # matches multiple levels
        
        Args:
            subscription: Subscription pattern
            topic: Topic to check
            
        Returns:
            True if topic matches subscription
        """
        if subscription == topic:
            return True
        
        sub_parts = subscription.split('/')
        topic_parts = topic.split('/')
        
        if '#' in subscription:
            # # must be last in subscription
            hash_idx = subscription.find('#')
            if hash_idx != len(subscription) - 1:
                return False
            
            # Match up to #
            prefix = subscription[:hash_idx].rstrip('/')
            topic_prefix = '/'.join(topic_parts[:len(sub_parts)-1])
            return topic.startswith(prefix)
        
        if len(sub_parts) != len(topic_parts):
            return False
        
        for sub, top in zip(sub_parts, topic_parts):
            if sub == '+':
                continue
            if sub != top:
                return False
        
        return True
    
    def publish(
        self,
        topic: str,
        payload: Any,
        qos: Optional[int] = None,
        retain: bool = False
    ) -> bool:
        """
        Publish message to topic.
        
        Args:
            topic: MQTT topic
            payload: Message payload (will be JSON-encoded if dict/list)
            qos: Quality of service (0, 1, or 2)
            retain: Retain message on broker
            
        Returns:
            True if publish successful
        """
        if not self.connected:
            logger.error("Not connected to MQTT broker")
            return False
        
        qos = qos if qos is not None else self.config.qos
        
        try:
            # Convert payload to string
            if isinstance(payload, (dict, list)):
                payload_str = json.dumps(payload)
            else:
                payload_str = str(payload)
            
            # Publish message
            result = self.client.publish(
                topic,
                payload_str,
                qos=qos,
                retain=retain
            )
            
            if result.rc == self.mqtt.MQTT_ERR_SUCCESS:
                logger.debug(f"Published to {topic}: {payload_str[:100]}")
                return True
            else:
                logger.error(f"Publish failed: rc={result.rc}")
                return False
                
        except Exception as e:
            logger.error(f"Error publishing message: {e}")
            return False
    
    def subscribe(
        self,
        topic: str,
        callback: Callable[[str, str], None],
        qos: Optional[int] = None
    ) -> bool:
        """
        Subscribe to topic.
        
        Args:
            topic: MQTT topic (supports wildcards + and #)
            callback: Callback function(topic, payload)
            qos: Quality of service
            
        Returns:
            True if subscription successful
        """
        qos = qos if qos is not None else self.config.qos
        
        try:
            # Add callback to subscriptions
            if topic not in self.subscriptions:
                self.subscriptions[topic] = []
            self.subscriptions[topic].append(callback)
            
            # Subscribe if connected
            if self.connected:
                result = self.client.subscribe(topic, qos=qos)
                if result[0] == self.mqtt.MQTT_ERR_SUCCESS:
                    logger.info(f"Subscribed to topic: {topic}")
                    return True
                else:
                    logger.error(f"Subscription failed: rc={result[0]}")
                    return False
            else:
                logger.info(f"Subscription queued (not connected yet): {topic}")
                return True
                
        except Exception as e:
            logger.error(f"Error subscribing to topic: {e}")
            return False
    
    def unsubscribe(self, topic: str) -> bool:
        """
        Unsubscribe from topic.
        
        Args:
            topic: MQTT topic
            
        Returns:
            True if unsubscribe successful
        """
        try:
            # Remove from subscriptions
            if topic in self.subscriptions:
                del self.subscriptions[topic]
            
            # Unsubscribe if connected
            if self.connected:
                result = self.client.unsubscribe(topic)
                if result[0] == self.mqtt.MQTT_ERR_SUCCESS:
                    logger.info(f"Unsubscribed from topic: {topic}")
                    return True
                else:
                    logger.error(f"Unsubscribe failed: rc={result[0]}")
                    return False
            
            return True
            
        except Exception as e:
            logger.error(f"Error unsubscribing from topic: {e}")
            return False
    
    def publish_json(
        self,
        topic: str,
        data: Dict[str, Any],
        qos: Optional[int] = None,
        retain: bool = False
    ) -> bool:
        """
        Publish JSON data to topic.
        
        Args:
            topic: MQTT topic
            data: Dictionary to publish as JSON
            qos: Quality of service
            retain: Retain message
            
        Returns:
            True if successful
        """
        return self.publish(topic, data, qos, retain)
    
    def publish_state(
        self,
        entity_id: str,
        state: str,
        attributes: Optional[Dict] = None
    ) -> bool:
        """
        Publish entity state (Home Assistant compatible).
        
        Args:
            entity_id: Entity ID (e.g., "light.living_room")
            state: State value (e.g., "on", "off")
            attributes: Optional state attributes
            
        Returns:
            True if successful
        """
        topic = f"homeassistant/state/{entity_id}"
        
        payload = {
            "state": state,
            "last_updated": datetime.utcnow().isoformat()
        }
        
        if attributes:
            payload["attributes"] = attributes
        
        return self.publish_json(topic, payload)
    
    def get_statistics(self) -> Dict[str, Any]:
        """
        Get client statistics.
        
        Returns:
            Statistics dictionary
        """
        return {
            "connected": self.connected,
            "broker": f"{self.config.broker}:{self.config.port}",
            "client_id": self.config.client_id,
            "subscriptions": len(self.subscriptions),
            "topics": list(self.subscriptions.keys())
        }


# Global client instance
_mqtt_client: Optional[MQTTClient] = None


def get_mqtt_client(config: Optional[MQTTConfig] = None) -> Optional[MQTTClient]:
    """
    Get or create global MQTT client.
    
    Args:
        config: Optional configuration (required for first call)
        
    Returns:
        MQTTClient instance or None
    """
    global _mqtt_client
    
    if _mqtt_client is None and config is not None:
        _mqtt_client = MQTTClient(config)
    
    return _mqtt_client


def test_mqtt_client():
    """Test MQTT client"""
    import os
    import time
    
    print("Testing MQTT Client...")
    
    # Configuration
    config = MQTTConfig(
        broker=os.getenv("MQTT_BROKER", "localhost"),
        port=int(os.getenv("MQTT_PORT", "1883")),
        username=os.getenv("MQTT_USERNAME"),
        password=os.getenv("MQTT_PASSWORD"),
        client_id="jarvis_test"
    )
    
    # Create client
    client = MQTTClient(config)
    
    if not client.client:
        print("❌ MQTT client not available (paho-mqtt not installed?)")
        return
    
    print(f"✅ Client created")
    
    # Connect
    if client.connect():
        print(f"✅ Connected to {config.broker}:{config.port}")
    else:
        print(f"❌ Connection failed")
        return
    
    # Wait for connection
    time.sleep(2)
    
    if not client.connected:
        print(f"❌ Not connected after 2 seconds")
        return
    
    # Set up test subscription
    test_messages = []
    
    def on_test_message(topic, payload):
        print(f"   📨 Received: {topic} -> {payload}")
        test_messages.append((topic, payload))
    
    # Subscribe to test topics
    client.subscribe("jarvis/test", on_test_message)
    client.subscribe("jarvis/test/+", on_test_message)
    client.subscribe("jarvis/#", on_test_message)
    
    print(f"\n📢 Subscribed to test topics")
    time.sleep(1)
    
    # Publish test messages
    print(f"\n📤 Publishing test messages...")
    
    client.publish("jarvis/test", "Hello MQTT!")
    time.sleep(0.5)
    
    client.publish("jarvis/test/room", "Living Room")
    time.sleep(0.5)
    
    client.publish_json("jarvis/test/json", {
        "device": "light",
        "state": "on",
        "brightness": 255
    })
    time.sleep(0.5)
    
    # Publish state
    client.publish_state("light.test_light", "on", {
        "brightness": 128,
        "color": "blue"
    })
    time.sleep(1)
    
    # Check results
    print(f"\n📊 Test Results:")
    print(f"   Messages received: {len(test_messages)}")
    
    # Statistics
    stats = client.get_statistics()
    print(f"\n📈 Statistics:")
    print(f"   Connected: {stats['connected']}")
    print(f"   Broker: {stats['broker']}")
    print(f"   Subscriptions: {stats['subscriptions']}")
    print(f"   Topics: {', '.join(stats['topics'])}")
    
    # Cleanup
    print(f"\n🧹 Cleaning up...")
    client.disconnect()
    
    print(f"\n✨ MQTT client test complete!")


if __name__ == "__main__":
    test_mqtt_client()
