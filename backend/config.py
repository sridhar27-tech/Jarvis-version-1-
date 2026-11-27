"""
JARVIS Configuration Module
Central configuration for all application settings.
"""

import os
from pathlib import Path

class Settings:
    """Application settings and configuration"""
    
    # API Server Configuration
    HOST: str = "127.0.0.1"
    PORT: int = 8000
    DEBUG: bool = True
    
    # Ollama Configuration
    OLLAMA_HOST: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "llama3"
    OLLAMA_FALLBACK_MODEL: str = "mistral"
    OLLAMA_TIMEOUT: int = 120
    
    # Memory Configuration
    MEMORY_DIR: Path = Path.home() / ".jarvis"
    MEMORY_FILE: str = "memory.json"
    MAX_MEMORY_SIZE: int = 1000  # Maximum conversation entries
    
    # Voice Configuration
    VOICE_RATE: int = 175  # Speech rate (words per minute)
    VOICE_VOLUME: float = 0.9  # Volume (0.0 to 1.0)
    VOICE_GENDER: str = "male"  # Voice gender preference
    
    # Speech Recognition Configuration
    SPEECH_ENERGY_THRESHOLD: int = 4000
    SPEECH_PAUSE_THRESHOLD: float = 0.8
    SPEECH_TIMEOUT: int = 5
    SPEECH_PHRASE_TIMEOUT: int = 10
    
    # AI Behavior Configuration
    SYSTEM_PROMPT: str = """You are JARVIS, an advanced AI assistant inspired by Tony Stark's AI companion. 
You are helpful, intelligent, sophisticated, and have a touch of wit. You provide concise but comprehensive 
answers. You can engage in casual conversation, answer questions, help with tasks, and provide information. 
Always maintain a professional yet personable tone."""
    
    MAX_RESPONSE_LENGTH: int = 500
    TEMPERATURE: float = 0.7
    
    # Skills Configuration
    WEB_SEARCH_MAX_RESULTS: int = 5
    
    # API Configuration
    CORS_ORIGINS: list = ["*"]
    API_TIMEOUT: int = 60
    
    def __init__(self):
        """Initialize settings and create necessary directories"""
        self.MEMORY_DIR.mkdir(parents=True, exist_ok=True)
    
    @property
    def memory_path(self) -> Path:
        """Get full path to memory file"""
        return self.MEMORY_DIR / self.MEMORY_FILE

# Global settings instance
settings = Settings()
