"""
AI Model Registry
Manages multiple AI models (Ollama, OpenAI, Anthropic)
"""

from enum import Enum
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
import os
import logging

logger = logging.getLogger(__name__)


class ModelProvider(str, Enum):
    """AI Model Providers"""
    OLLAMA = "ollama"
    OPENAI = "openai"
    ANTHROPIC = "anthropic"


class ModelCapability(str, Enum):
    """Model Capabilities"""
    CHAT = "chat"
    CODE = "code"
    VISION = "vision"
    FUNCTION_CALLING = "function_calling"


@dataclass
class ModelInfo:
    """Information about an AI model"""
    id: str
    name: str
    provider: ModelProvider
    capabilities: List[ModelCapability]
    context_window: int
    max_tokens: int
    cost_per_1k_tokens: float = 0.0
    requires_api_key: bool = False
    description: str = ""


class ModelRegistry:
    """Registry of available AI models"""
    
    def __init__(self):
        self.models: Dict[str, ModelInfo] = {}
        self._register_default_models()
    
    def _register_default_models(self):
        """Register default models"""
        
        # Ollama Models (Local, Free)
        self.register(ModelInfo(
            id="llama3",
            name="Llama 3",
            provider=ModelProvider.OLLAMA,
            capabilities=[ModelCapability.CHAT, ModelCapability.CODE],
            context_window=8192,
            max_tokens=4096,
            description="Meta's Llama 3 - Powerful general-purpose model"
        ))
        
        self.register(ModelInfo(
            id="mistral",
            name="Mistral",
            provider=ModelProvider.OLLAMA,
            capabilities=[ModelCapability.CHAT, ModelCapability.CODE],
            context_window=8192,
            max_tokens=4096,
            description="Mistral AI - Fast and efficient model"
        ))
        
        self.register(ModelInfo(
            id="codellama",
            name="Code Llama",
            provider=ModelProvider.OLLAMA,
            capabilities=[ModelCapability.CODE],
            context_window=16384,
            max_tokens=8192,
            description="Meta's Code Llama - Specialized for code generation"
        ))
        
        self.register(ModelInfo(
            id="llama2",
            name="Llama 2",
            provider=ModelProvider.OLLAMA,
            capabilities=[ModelCapability.CHAT],
            context_window=4096,
            max_tokens=2048,
            description="Meta's Llama 2 - Reliable general-purpose model"
        ))
        
        self.register(ModelInfo(
            id="phi3",
            name="Phi-3",
            provider=ModelProvider.OLLAMA,
            capabilities=[ModelCapability.CHAT],
            context_window=4096,
            max_tokens=2048,
            description="Microsoft's Phi-3 - Compact and efficient"
        ))
        
        # OpenAI Models (Requires API Key)
        self.register(ModelInfo(
            id="gpt-4",
            name="GPT-4",
            provider=ModelProvider.OPENAI,
            capabilities=[ModelCapability.CHAT, ModelCapability.CODE, ModelCapability.FUNCTION_CALLING],
            context_window=8192,
            max_tokens=4096,
            cost_per_1k_tokens=0.03,
            requires_api_key=True,
            description="OpenAI's GPT-4 - Most capable model"
        ))
        
        self.register(ModelInfo(
            id="gpt-4-turbo",
            name="GPT-4 Turbo",
            provider=ModelProvider.OPENAI,
            capabilities=[ModelCapability.CHAT, ModelCapability.CODE, ModelCapability.VISION, ModelCapability.FUNCTION_CALLING],
            context_window=128000,
            max_tokens=4096,
            cost_per_1k_tokens=0.01,
            requires_api_key=True,
            description="OpenAI's GPT-4 Turbo - Faster and cheaper than GPT-4"
        ))
        
        self.register(ModelInfo(
            id="gpt-3.5-turbo",
            name="GPT-3.5 Turbo",
            provider=ModelProvider.OPENAI,
            capabilities=[ModelCapability.CHAT, ModelCapability.CODE, ModelCapability.FUNCTION_CALLING],
            context_window=16384,
            max_tokens=4096,
            cost_per_1k_tokens=0.001,
            requires_api_key=True,
            description="OpenAI's GPT-3.5 Turbo - Fast and cost-effective"
        ))
        
        # Anthropic Models (Requires API Key)
        self.register(ModelInfo(
            id="claude-3-opus-20240229",
            name="Claude 3 Opus",
            provider=ModelProvider.ANTHROPIC,
            capabilities=[ModelCapability.CHAT, ModelCapability.CODE, ModelCapability.VISION],
            context_window=200000,
            max_tokens=4096,
            cost_per_1k_tokens=0.015,
            requires_api_key=True,
            description="Anthropic's Claude 3 Opus - Most powerful Claude model"
        ))
        
        self.register(ModelInfo(
            id="claude-3-sonnet-20240229",
            name="Claude 3 Sonnet",
            provider=ModelProvider.ANTHROPIC,
            capabilities=[ModelCapability.CHAT, ModelCapability.CODE, ModelCapability.VISION],
            context_window=200000,
            max_tokens=4096,
            cost_per_1k_tokens=0.003,
            requires_api_key=True,
            description="Anthropic's Claude 3 Sonnet - Balanced performance and cost"
        ))
        
        self.register(ModelInfo(
            id="claude-3-haiku-20240307",
            name="Claude 3 Haiku",
            provider=ModelProvider.ANTHROPIC,
            capabilities=[ModelCapability.CHAT, ModelCapability.CODE],
            context_window=200000,
            max_tokens=4096,
            cost_per_1k_tokens=0.00025,
            requires_api_key=True,
            description="Anthropic's Claude 3 Haiku - Fastest and most compact"
        ))
    
    def register(self, model: ModelInfo):
        """Register a new model"""
        self.models[model.id] = model
        logger.info(f"Registered model: {model.name} ({model.provider.value})")
    
    def get(self, model_id: str) -> Optional[ModelInfo]:
        """Get model by ID"""
        return self.models.get(model_id)
    
    def list_models(
        self,
        provider: Optional[ModelProvider] = None,
        capability: Optional[ModelCapability] = None,
        api_key_available: bool = False
    ) -> List[ModelInfo]:
        """
        List available models with filters
        
        Args:
            provider: Filter by provider
            capability: Filter by capability
            api_key_available: If False, exclude models requiring API keys
        """
        models = list(self.models.values())
        
        if provider:
            models = [m for m in models if m.provider == provider]
        
        if capability:
            models = [m for m in models if capability in m.capabilities]
        
        if not api_key_available:
            models = [m for m in models if not m.requires_api_key]
        
        return models
    
    def get_default_model(self) -> str:
        """Get default model ID"""
        # Prefer Ollama models (free, local)
        ollama_models = self.list_models(provider=ModelProvider.OLLAMA)
        if ollama_models:
            return ollama_models[0].id
        
        # Fallback to any available model
        all_models = self.list_models()
        return all_models[0].id if all_models else "llama3"
    
    def is_model_available(self, model_id: str) -> bool:
        """Check if a model is available and accessible"""
        model = self.get(model_id)
        if not model:
            return False
        
        # Check if API key required and available
        if model.requires_api_key:
            if model.provider == ModelProvider.OPENAI:
                return bool(os.getenv("OPENAI_API_KEY"))
            elif model.provider == ModelProvider.ANTHROPIC:
                return bool(os.getenv("ANTHROPIC_API_KEY"))
        
        return True
    
    def get_model_config(self, model_id: str) -> Dict[str, Any]:
        """Get model configuration for inference"""
        model = self.get(model_id)
        if not model:
            raise ValueError(f"Model not found: {model_id}")
        
        config = {
            "model_id": model.id,
            "provider": model.provider.value,
            "max_tokens": model.max_tokens,
            "context_window": model.context_window
        }
        
        # Add provider-specific configuration
        if model.provider == ModelProvider.OLLAMA:
            config["base_url"] = os.getenv("OLLAMA_HOST", "http://localhost:11434")
        elif model.provider == ModelProvider.OPENAI:
            config["api_key"] = os.getenv("OPENAI_API_KEY")
            config["organization"] = os.getenv("OPENAI_ORGANIZATION")
        elif model.provider == ModelProvider.ANTHROPIC:
            config["api_key"] = os.getenv("ANTHROPIC_API_KEY")
        
        return config


# Global registry instance
registry = ModelRegistry()
