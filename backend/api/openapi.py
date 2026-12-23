"""
OpenAPI / Swagger Metadata Configuration for JARVIS v2.0
Provides structured API documentation tags and contact/license metadata.
"""

OPENAPI_TAGS = [
    {"name": "System", "description": "Health check, status, and system information."},
    {"name": "Authentication", "description": "JWT registration, login, and token refresh."},
    {"name": "Users", "description": "User profile and preference management."},
    {"name": "Conversations", "description": "Conversation history, summarization, and topic tracking."},
    {"name": "Models", "description": "Multi-model LLM registry and runtime model switching."},
    {"name": "RAG", "description": "Document ingestion, embeddings, and ChromaDB retrieval."},
    {"name": "Personality", "description": "Dynamic personality modes and system prompt templates."},
    {"name": "Voice & Audio", "description": "Wake word detection, Vosk STT, Coqui TTS, voice cloning, and denoising."},
    {"name": "Languages", "description": "Multi-language detection and translation."},
    {"name": "Integrations", "description": "Google Calendar, Gmail, Spotify, Weather, RSS, and Browser automation."},
    {"name": "WebSocket", "description": "Real-time bidirectional chat and event streaming."},
    {"name": "Cache", "description": "Cache statistics and invalidation controls."},
]

API_DESCRIPTION = """
**JARVIS AI Assistant v2.0.0** REST & WebSocket API.

Features:
- Multi-model AI (Ollama, OpenAI, Anthropic) with RAG context injection
- JWT Authentication & per-user settings
- Advanced Voice (Wake word, Vosk offline STT, Coqui TTS, Voice Cloning, Audio Denoising)
- Integrations (Home Assistant, MQTT, Google Calendar, Gmail, Spotify, OpenWeatherMap, RSS, Selenium)
- Real-time WebSocket chat & events
"""
