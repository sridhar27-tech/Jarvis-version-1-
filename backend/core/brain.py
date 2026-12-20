"""
JARVIS Brain Module
Handles interaction with Ollama LLM for AI-powered responses.
"""

import ollama
from typing import Optional, Dict, List
from config import settings
from core.personality import personality_system, PersonalityMode
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class Brain:
    """AI Brain powered by Ollama"""
    
    def __init__(self):
        """Initialize the brain with Ollama client"""
        self.client = ollama.Client(host=settings.OLLAMA_HOST)
        self.model = settings.OLLAMA_MODEL
        self.fallback_model = settings.OLLAMA_FALLBACK_MODEL
        self.system_prompt = settings.SYSTEM_PROMPT
        self.personality_mode = PersonalityMode.PROFESSIONAL
        self._verify_connection()
    
    def _verify_connection(self) -> bool:
        """Verify connection to Ollama and check model availability"""
        try:
            models = self.client.list()
            available_models = [model['name'] for model in models.get('models', [])]
            
            logger.info(f"Connected to Ollama. Available models: {available_models}")
            
            # Check if primary model is available
            if not any(self.model in model for model in available_models):
                logger.warning(f"Primary model '{self.model}' not found. Checking fallback...")
                
                # Try fallback model
                if not any(self.fallback_model in model for model in available_models):
                    logger.error(f"Neither '{self.model}' nor '{self.fallback_model}' available!")
                    return False
                else:
                    logger.info(f"Using fallback model: {self.fallback_model}")
                    self.model = self.fallback_model
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to connect to Ollama: {e}")
            return False
    
    def think(self, query: str, conversation_history: Optional[List[Dict]] = None, rag_context: Optional[List[Dict]] = None, personality_mode: Optional[PersonalityMode] = None) -> str:
        """
        Process a query and generate a response using the LLM.
        
        Args:
            query: User's input query
            conversation_history: Optional list of previous messages for context
            rag_context: Optional list of RAG-retrieved documents for context
            personality_mode: Optional personality mode override
            
        Returns:
            str: Generated response from the AI
        """
        try:
            # Build messages for context
            messages = []
            
            # Get personality-aware system prompt
            mode = personality_mode or self.personality_mode
            system_content = personality_system.get_system_prompt(mode)
            
            # Inject RAG context into system prompt if provided
            if rag_context and len(rag_context) > 0:
                context_text = self._format_rag_context(rag_context)
                system_content += f"\n\n{context_text}"
            
            messages.append({
                "role": "system",
                "content": system_content
            })
            
            # Add conversation history if provided
            if conversation_history:
                # Only include last 10 messages for context window management
                recent_history = conversation_history[-10:]
                for msg in recent_history:
                    messages.append({
                        "role": msg.get("role", "user"),
                        "content": msg.get("content", "")
                    })
            
            # Add current query
            messages.append({
                "role": "user",
                "content": query
            })
            
            # Generate response using Ollama
            logger.info(f"Generating response for query: {query[:50]}... (mode: {mode.value})")
            if rag_context:
                logger.info(f"Using RAG context: {len(rag_context)} documents")
            
            response = self.client.chat(
                model=self.model,
                messages=messages,
                options={
                    "temperature": settings.TEMPERATURE,
                    "num_predict": settings.MAX_RESPONSE_LENGTH,
                }
            )
            
            # Extract response content
            answer = response['message']['content'].strip()
            
            logger.info(f"Generated response: {answer[:50]}...")
            return answer
            
        except Exception as e:
            logger.error(f"Error generating response: {e}")
            return f"I apologize, but I encountered an error processing your request: {str(e)}"
    
    def _format_rag_context(self, rag_results: List[Dict]) -> str:
        """
        Format RAG search results into context for the LLM
        
        Args:
            rag_results: List of RAG search results with text and metadata
            
        Returns:
            str: Formatted context string
        """
        if not rag_results:
            return ""
        
        context_parts = ["RELEVANT INFORMATION FROM KNOWLEDGE BASE:"]
        context_parts.append("=" * 60)
        
        for idx, result in enumerate(rag_results, 1):
            text = result.get('text', '').strip()
            metadata = result.get('metadata', {})
            similarity = result.get('similarity', 0.0)
            
            # Add document source info
            filename = metadata.get('filename', 'Unknown')
            context_parts.append(f"\n[Document {idx}: {filename} (relevance: {similarity:.2f})]")
            context_parts.append(text)
            context_parts.append("-" * 40)
        
        context_parts.append("\nPlease use the above information to answer the user's question accurately.")
        context_parts.append("If the information is not sufficient, say so clearly.")
        
        return "\n".join(context_parts)
    
    def get_model_info(self) -> Dict[str, any]:
        """
        Get information about the current model.
        
        Returns:
            dict: Model information
        """
        try:
            models = self.client.list()
            current_model = None
            
            for model in models.get('models', []):
                if self.model in model['name']:
                    current_model = model
                    break
            
            return {
                "name": self.model,
                "available": current_model is not None,
                "details": current_model if current_model else {}
            }
            
        except Exception as e:
            logger.error(f"Error getting model info: {e}")
            return {
                "name": self.model,
                "available": False,
                "error": str(e)
            }
    
    def is_connected(self) -> bool:
        """
        Check if Ollama is connected and responsive.
        
        Returns:
            bool: Connection status
        """
        try:
            self.client.list()
            return True
        except Exception:
            return False
    
    def set_personality_mode(self, mode: PersonalityMode) -> bool:
        """
        Set the personality mode for responses.
        
        Args:
            mode: Personality mode to use
            
        Returns:
            bool: Success status
        """
        if personality_system.set_mode(mode):
            self.personality_mode = mode
            return True
        return False
    
    def get_personality_mode(self) -> PersonalityMode:
        """
        Get current personality mode.
        
        Returns:
            PersonalityMode: Current mode
        """
        return self.personality_mode

# Global brain instance
brain = Brain()
