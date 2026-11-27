"""
JARVIS Base Skill Module
Abstract base class for all JARVIS skills.
"""

from abc import ABC, abstractmethod
from typing import Optional, Dict, Any
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class BaseSkill(ABC):
    """Abstract base class for JARVIS skills"""
    
    def __init__(self):
        """Initialize the skill"""
        self.name = self.__class__.__name__
        self.description = self.__doc__ or "No description available"
        self.enabled = True
        logger.info(f"Skill loaded: {self.name}")
    
    @abstractmethod
    def can_handle(self, query: str) -> bool:
        """
        Determine if this skill can handle the given query.
        
        Args:
            query: User's input query
            
        Returns:
            bool: True if this skill can handle the query
        """
        pass
    
    @abstractmethod
    def execute(self, query: str, context: Optional[Dict[str, Any]] = None) -> str:
        """
        Execute the skill and return a response.
        
        Args:
            query: User's input query
            context: Optional context information
            
        Returns:
            str: Skill response
        """
        pass
    
    def get_info(self) -> Dict[str, Any]:
        """
        Get information about this skill.
        
        Returns:
            dict: Skill information
        """
        return {
            "name": self.name,
            "description": self.description,
            "enabled": self.enabled
        }
    
    def enable(self):
        """Enable this skill"""
        self.enabled = True
        logger.info(f"Skill enabled: {self.name}")
    
    def disable(self):
        """Disable this skill"""
        self.enabled = False
        logger.info(f"Skill disabled: {self.name}")
    
    def __str__(self) -> str:
        """String representation of the skill"""
        return f"{self.name} ({'enabled' if self.enabled else 'disabled'})"
    
    def __repr__(self) -> str:
        """Developer representation of the skill"""
        return f"<{self.name}: {self.description[:50]}>"
