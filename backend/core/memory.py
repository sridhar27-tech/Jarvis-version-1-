"""
JARVIS Memory Module
Manages conversation history and persistent storage.
"""

import json
from typing import List, Dict, Optional
from datetime import datetime
from pathlib import Path
from config import settings
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ConversationMemory:
    """Manages conversation history with persistent storage"""
    
    def __init__(self, memory_path: Optional[Path] = None):
        """
        Initialize conversation memory.
        
        Args:
            memory_path: Optional custom path for memory storage
        """
        self.memory_path = memory_path or settings.memory_path
        self.messages: List[Dict] = []
        self.load()
    
    def add_message(self, role: str, content: str, metadata: Optional[Dict] = None) -> Dict:
        """
        Add a message to conversation history.
        
        Args:
            role: Message role (user, assistant, system)
            content: Message content
            metadata: Optional additional metadata
            
        Returns:
            dict: The created message
        """
        message = {
            "role": role,
            "content": content,
            "timestamp": datetime.now().isoformat(),
            "metadata": metadata or {}
        }
        
        self.messages.append(message)
        
        # Enforce maximum memory size
        if len(self.messages) > settings.MAX_MEMORY_SIZE:
            self.messages = self.messages[-settings.MAX_MEMORY_SIZE:]
            logger.info(f"Trimmed memory to {settings.MAX_MEMORY_SIZE} messages")
        
        self.save()
        return message
    
    def get_history(self, limit: Optional[int] = None) -> List[Dict]:
        """
        Retrieve conversation history.
        
        Args:
            limit: Optional limit on number of messages to return
            
        Returns:
            list: List of messages
        """
        if limit:
            return self.messages[-limit:]
        return self.messages.copy()
    
    def get_conversation_context(self, limit: int = 10) -> List[Dict]:
        """
        Get recent conversation for context in AI queries.
        
        Args:
            limit: Number of recent messages to include
            
        Returns:
            list: Recent messages formatted for AI context
        """
        recent_messages = self.messages[-limit:] if len(self.messages) > limit else self.messages
        
        # Format for AI consumption (only role and content)
        context = []
        for msg in recent_messages:
            if msg["role"] in ["user", "assistant"]:
                context.append({
                    "role": msg["role"],
                    "content": msg["content"]
                })
        
        return context
    
    def clear(self) -> int:
        """
        Clear all conversation history.
        
        Returns:
            int: Number of messages cleared
        """
        count = len(self.messages)
        self.messages = []
        self.save()
        logger.info(f"Cleared {count} messages from memory")
        return count
    
    def save(self) -> bool:
        """
        Save conversation history to disk.
        
        Returns:
            bool: Success status
        """
        try:
            # Ensure directory exists
            self.memory_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Write to file with pretty formatting
            with open(self.memory_path, 'w', encoding='utf-8') as f:
                json.dump({
                    "version": "1.0.0",
                    "last_updated": datetime.now().isoformat(),
                    "message_count": len(self.messages),
                    "messages": self.messages
                }, f, indent=2, ensure_ascii=False)
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to save memory: {e}")
            return False
    
    def load(self) -> bool:
        """
        Load conversation history from disk.
        
        Returns:
            bool: Success status
        """
        try:
            if not self.memory_path.exists():
                logger.info("No existing memory file found. Starting fresh.")
                return False
            
            with open(self.memory_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            self.messages = data.get("messages", [])
            logger.info(f"Loaded {len(self.messages)} messages from memory")
            return True
            
        except json.JSONDecodeError as e:
            logger.error(f"Corrupted memory file: {e}. Starting fresh.")
            self.messages = []
            return False
            
        except Exception as e:
            logger.error(f"Failed to load memory: {e}")
            self.messages = []
            return False
    
    def get_stats(self) -> Dict:
        """
        Get statistics about conversation history.
        
        Returns:
            dict: Memory statistics
        """
        user_messages = sum(1 for msg in self.messages if msg["role"] == "user")
        assistant_messages = sum(1 for msg in self.messages if msg["role"] == "assistant")
        
        return {
            "total_messages": len(self.messages),
            "user_messages": user_messages,
            "assistant_messages": assistant_messages,
            "memory_path": str(self.memory_path),
            "last_message": self.messages[-1] if self.messages else None
        }
    
    def search(self, query: str, limit: int = 10) -> List[Dict]:
        """
        Search conversation history for messages containing query.
        
        Args:
            query: Search query
            limit: Maximum results to return
            
        Returns:
            list: Matching messages
        """
        query_lower = query.lower()
        results = []
        
        for msg in reversed(self.messages):
            if query_lower in msg["content"].lower():
                results.append(msg)
                if len(results) >= limit:
                    break
        
        return results

# Global memory instance
memory = ConversationMemory()
