"""
JARVIS Time Skill
Handles time and date related queries.
"""

from .base_skill import BaseSkill
from typing import Optional, Dict, Any
from datetime import datetime
import re

class TimeSkill(BaseSkill):
    """Skill for handling time and date queries"""
    
    def __init__(self):
        """Initialize time skill with patterns"""
        super().__init__()
        
        self.time_keywords = [
            "time", "clock", "hour", "minute",
            "what time is it", "current time", "tell me the time"
        ]
        
        self.date_keywords = [
            "date", "today", "day", "month", "year",
            "what's the date", "current date", "tell me the date",
            "what day is it"
        ]
        
        self.datetime_keywords = [
            "date and time", "time and date", "datetime"
        ]
    
    def can_handle(self, query: str) -> bool:
        """
        Check if query is asking about time or date.
        
        Args:
            query: User's input query
            
        Returns:
            bool: True if query is time/date related
        """
        query_lower = query.lower().strip()
        
        # Check for time keywords
        for keyword in self.time_keywords:
            if keyword in query_lower:
                return True
        
        # Check for date keywords
        for keyword in self.date_keywords:
            if keyword in query_lower:
                return True
        
        # Check for datetime keywords
        for keyword in self.datetime_keywords:
            if keyword in query_lower:
                return True
        
        return False
    
    def execute(self, query: str, context: Optional[Dict[str, Any]] = None) -> str:
        """
        Provide time and/or date information.
        
        Args:
            query: User's query
            context: Optional context information
            
        Returns:
            str: Time/date response
        """
        query_lower = query.lower()
        now = datetime.now()
        
        # Check what user is asking for
        asking_for_time = any(keyword in query_lower for keyword in self.time_keywords)
        asking_for_date = any(keyword in query_lower for keyword in self.date_keywords)
        asking_for_both = any(keyword in query_lower for keyword in self.datetime_keywords)
        
        if asking_for_both or (asking_for_time and asking_for_date):
            return self._get_datetime_response(now)
        elif asking_for_time:
            return self._get_time_response(now)
        elif asking_for_date:
            return self._get_date_response(now)
        else:
            # Default to full datetime
            return self._get_datetime_response(now)
    
    def _get_time_response(self, dt: datetime) -> str:
        """
        Generate time-only response.
        
        Args:
            dt: DateTime object
            
        Returns:
            str: Time response
        """
        time_12hr = dt.strftime("%I:%M %p")
        time_24hr = dt.strftime("%H:%M")
        
        return f"The current time is {time_12hr} ({time_24hr})."
    
    def _get_date_response(self, dt: datetime) -> str:
        """
        Generate date-only response.
        
        Args:
            dt: DateTime object
            
        Returns:
            str: Date response
        """
        # Full date format
        date_full = dt.strftime("%A, %B %d, %Y")
        
        # Add ordinal suffix
        day = dt.day
        if 10 <= day % 100 <= 20:
            suffix = "th"
        else:
            suffix = {1: "st", 2: "nd", 3: "rd"}.get(day % 10, "th")
        
        date_with_suffix = dt.strftime(f"%A, %B {day}{suffix}, %Y")
        
        return f"Today is {date_with_suffix}."
    
    def _get_datetime_response(self, dt: datetime) -> str:
        """
        Generate combined date and time response.
        
        Args:
            dt: DateTime object
            
        Returns:
            str: Combined response
        """
        time_str = dt.strftime("%I:%M %p")
        
        # Add ordinal suffix
        day = dt.day
        if 10 <= day % 100 <= 20:
            suffix = "th"
        else:
            suffix = {1: "st", 2: "nd", 3: "rd"}.get(day % 10, "th")
        
        date_str = dt.strftime(f"%A, %B {day}{suffix}, %Y")
        
        return f"It is currently {time_str} on {date_str}."

# Create skill instance
time_skill = TimeSkill()
