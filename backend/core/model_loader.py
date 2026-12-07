"""
AI Model Loader
Loads and manages inference for different AI model providers
"""

from typing import List, Dict, Any, Optional
import logging
import ollama
from openai import OpenAI
from anthropic import Anthropic

from .model_registry import ModelProvider, registry

logger = logging.getLogger(__name__)


class ModelLoader:
    """Loads and manages AI models from different providers"""
    
    def __init__(self):
        self.ollama_client = None
        self.openai_client = None
        self.anthropic_client = None
    
    def load_model(self, model_id: str):
        """
        Load a model by ID
        
        Args:
            model_id: Model identifier from registry
        """
        model_info = registry.get(model_id)
        if not model_info:
            raise ValueError(f"Model not found: {model_id}")
        
        if not registry.is_model_available(model_id):
            raise ValueError(f"Model not available (missing API key?): {model_id}")
        
        # Initialize appropriate client
        if model_info.provider == ModelProvider.OLLAMA:
            self._init_ollama()
        elif model_info.provider == ModelProvider.OPENAI:
            self._init_openai()
        elif model_info.provider == ModelProvider.ANTHROPIC:
            self._init_anthropic()
        
        logger.info(f"Loaded model: {model_info.name} ({model_info.provider.value})")
    
    def _init_ollama(self):
        """Initialize Ollama client"""
        if not self.ollama_client:
            self.ollama_client = ollama.Client()
            logger.info("Initialized Ollama client")
    
    def _init_openai(self):
        """Initialize OpenAI client"""
        if not self.openai_client:
            import os
            api_key = os.getenv("OPENAI_API_KEY")
            if not api_key:
                raise ValueError("OPENAI_API_KEY not set")
            self.openai_client = OpenAI(api_key=api_key)
            logger.info("Initialized OpenAI client")
    
    def _init_anthropic(self):
        """Initialize Anthropic client"""
        if not self.anthropic_client:
            import os
            api_key = os.getenv("ANTHROPIC_API_KEY")
            if not api_key:
                raise ValueError("ANTHROPIC_API_KEY not set")
            self.anthropic_client = Anthropic(api_key=api_key)
            logger.info("Initialized Anthropic client")
    
    def generate(
        self,
        model_id: str,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        stream: bool = False,
        **kwargs
    ) -> str:
        """
        Generate response from model
        
        Args:
            model_id: Model identifier
            messages: List of message dicts with 'role' and 'content'
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate
            stream: Whether to stream response
            **kwargs: Additional model-specific parameters
            
        Returns:
            str: Generated response
        """
        model_info = registry.get(model_id)
        if not model_info:
            raise ValueError(f"Model not found: {model_id}")
        
        # Route to appropriate provider
        if model_info.provider == ModelProvider.OLLAMA:
            return self._generate_ollama(model_id, messages, temperature, max_tokens, stream, **kwargs)
        elif model_info.provider == ModelProvider.OPENAI:
            return self._generate_openai(model_id, messages, temperature, max_tokens, stream, **kwargs)
        elif model_info.provider == ModelProvider.ANTHROPIC:
            return self._generate_anthropic(model_id, messages, temperature, max_tokens, stream, **kwargs)
        
        raise ValueError(f"Unsupported provider: {model_info.provider}")
    
    def _generate_ollama(
        self,
        model_id: str,
        messages: List[Dict[str, str]],
        temperature: float,
        max_tokens: Optional[int],
        stream: bool,
        **kwargs
    ) -> str:
        """Generate using Ollama"""
        self._init_ollama()
        
        try:
            response = ollama.chat(
                model=model_id,
                messages=messages,
                options={
                    "temperature": temperature,
                    "num_predict": max_tokens or 4096,
                    **kwargs
                }
            )
            
            return response['message']['content']
            
        except Exception as e:
            logger.error(f"Ollama generation error: {e}")
            raise
    
    def _generate_openai(
        self,
        model_id: str,
        messages: List[Dict[str, str]],
        temperature: float,
        max_tokens: Optional[int],
        stream: bool,
        **kwargs
    ) -> str:
        """Generate using OpenAI"""
        self._init_openai()
        
        try:
            response = self.openai_client.chat.completions.create(
                model=model_id,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens or 4096,
                **kwargs
            )
            
            return response.choices[0].message.content
            
        except Exception as e:
            logger.error(f"OpenAI generation error: {e}")
            raise
    
    def _generate_anthropic(
        self,
        model_id: str,
        messages: List[Dict[str, str]],
        temperature: float,
        max_tokens: Optional[int],
        stream: bool,
        **kwargs
    ) -> str:
        """Generate using Anthropic"""
        self._init_anthropic()
        
        try:
            # Anthropic uses slightly different message format
            # Extract system message if present
            system = None
            anthropic_messages = []
            
            for msg in messages:
                if msg["role"] == "system":
                    system = msg["content"]
                else:
                    anthropic_messages.append({
                        "role": msg["role"],
                        "content": msg["content"]
                    })
            
            response = self.anthropic_client.messages.create(
                model=model_id,
                messages=anthropic_messages,
                system=system,
                temperature=temperature,
                max_tokens=max_tokens or 4096,
                **kwargs
            )
            
            return response.content[0].text
            
        except Exception as e:
            logger.error(f"Anthropic generation error: {e}")
            raise
    
    def count_tokens(self, model_id: str, text: str) -> int:
        """
        Estimate token count for text
        
        Args:
            model_id: Model identifier
            text: Text to count tokens for
            
        Returns:
            int: Estimated token count
        """
        # Simple estimation: ~4 characters per token
        return len(text) // 4
    
    def get_available_models(self) -> List[str]:
        """Get list of available model IDs"""
        return [
            model.id for model in registry.list_models()
            if registry.is_model_available(model.id)
        ]


# Global loader instance
loader = ModelLoader()
