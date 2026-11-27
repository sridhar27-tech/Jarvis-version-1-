"""
JARVIS Greet Skill
Handles greeting interactions with users.
"""

from .base_skill import BaseSkill
from typing import Optional, Dict, Any
import random
from datetime import datetime

class GreetSkill(BaseSkill):
    """Skill for handling greetings and casual conversation starters"""
    
    def __init__(self):
        """Initialize greet skill with response templates"""
        super().__init__()
        
        self.greetings = [
            "hello", "hi", "hey", "greetings", "good morning", 
            "good afternoon", "good evening", "howdy", "what's up",
            "sup", "yo", "hola"
        ]
        
        self.responses = [
            "Hello! How may I assist you today?",
            "Greetings! I'm JARVIS, ready to help.",
            "Hello there! What can I do for you?",
            "Hi! I'm at your service.",
            "Good to hear from you! How can I help?",
            "Hello! Standing by for your requests.",
            "Greetings! All systems operational and ready to assist."
        ]
        
        self.time_based_greetings = {
            "morning": [
                "Good morning! Hope you're having a great start to your day.",
                "Good morning! Ready to make today productive?",
                "Morning! How can I help you today?"
            ],
            "afternoon": [
                "Good afternoon! How's your day going?",
                "Good afternoon! What can I do for you?",
                "Afternoon! Ready to assist."
            ],
            "evening": [
                "Good evening! How may I help you?",
                "Evening! What can I do for you tonight?",
                "Good evening! At your service."
            ],
            "night": [
                "Working late? How can I assist you?",
                "Good evening! Burning the midnight oil?",
                "Late night session? I'm here to help."
            ]
        }
    
    def can_handle(self, query: str) -> bool:
        """
        Check if query is a greeting.
        
        Args:
            query: User's input query
            
        Returns:
            bool: True if query contains greeting
        """
        query_lower = query.lower().strip()
        
        # Check for exact matches or starts with greeting
        for greeting in self.greetings:
            if query_lower == greeting or query_lower.startswith(greeting + " "):
                return True
        
        # Check if it's a short greeting-like message
        if len(query_lower.split()) <= 3:
            for greeting in self.greetings:
                if greeting in query_lower:
                    return True
        
        return False
    
    def execute(self, query: str, context: Optional[Dict[str, Any]] = None) -> str:
        """
        Generate a greeting response.
        
        Args:
            query: User's greeting
            context: Optional context information
            
        Returns:
            str: Greeting response
        """
        # Determine time of day
        current_hour = datetime.now().hour
        
        if 5 <= current_hour < 12:
            time_period = "morning"
        elif 12 <= current_hour < 17:
            time_period = "afternoon"
        elif 17 <= current_hour < 21:
            time_period = "evening"
        else:
            time_period = "night"
        
        # Check if user specified time-based greeting
        query_lower = query.lower()
        if "morning" in query_lower:
            responses = self.time_based_greetings["morning"]
        elif "afternoon" in query_lower:
            responses = self.time_based_greetings["afternoon"]
        elif "evening" in query_lower:
            responses = self.time_based_greetings["evening"]
        elif "night" in query_lower:
            responses = self.time_based_greetings["night"]
        else:
            # Use time-based greeting 50% of the time
            if random.random() > 0.5:
                responses = self.time_based_greetings[time_period]
            else:
                responses = self.responses
        
        return random.choice(responses)

# Create skill instance
greet_skill = GreetSkill()
