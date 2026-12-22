"""
JARVIS Calendar Natural Language Skill
Handles calendar-related queries using natural language.

This skill integrates with Google Calendar API to:
- Check upcoming events and appointments
- Create new calendar events
- Find free time slots
- Manage reminders
- Answer questions about schedule
"""

from .base_skill import BaseSkill
from typing import Optional, Dict, Any
import re
from datetime import datetime, timedelta
import logging

# Import calendar client if available
try:
    from ...integrations.google_calendar import get_calendar_client
    CALENDAR_AVAILABLE = True
except ImportError:
    CALENDAR_AVAILABLE = False

logger = logging.getLogger(__name__)


class CalendarSkill(BaseSkill):
    """Skill for handling calendar queries using natural language"""
    
    def __init__(self):
        """Initialize calendar skill with patterns"""
        super().__init__()
        
        # Calendar query patterns
        self.upcoming_patterns = [
            r"(what(?:'s| is) (?:on )?my (?:schedule|calendar))",
            r"(upcoming events?)",
            r"(meetings? (?:today|tomorrow|this week))",
            r"(do i have any(?:thing)? (?:scheduled|planned))",
            r"(appointments? (?:today|tomorrow))",
            r"(check (?:my )?(?:calendar|schedule))"
        ]
        
        self.create_patterns = [
            r"(create|schedule|add) (?:a |an )?(?:meeting|event|appointment)",
            r"(set up (?:a |an )?(?:meeting|event))",
            r"(plan (?:a |an )?(?:meeting|event))"
        ]
        
        self.free_time_patterns = [
            r"(when am i free)",
            r"(find (?:some )?free time)",
            r"(check my availability)",
            r"(do i have (?:any )?open(?:ing)?s?)"
        ]
        
        self.specific_time_patterns = [
            r"(what (?:do i have|is scheduled) (?:at|on) (.+))",
            r"(events? (?:at|on) (.+))"
        ]
        
        self.reminder_patterns = [
            r"(set (?:a |an )?reminder)",
            r"(remind me (?:about|to))"
        ]
        
        # Time phrase parsing
        self.time_phrases = {
            "today": 0,
            "tomorrow": 1,
            "this week": 7,
            "next week": 14,
            "this month": 30,
            "next month": 60,
            "in an hour": 1/24,
            "in a few hours": 4/24,
            "later today": 6/24,
        }
        
        # Day of week mapping
        self.days_of_week = {
            "monday": 0,
            "tuesday": 1,
            "wednesday": 2,
            "thursday": 3,
            "friday": 4,
            "saturday": 5,
            "sunday": 6
        }
        
        logger.info("Calendar skill initialized")
    
    def can_handle(self, query: str) -> bool:
        """
        Check if query is asking about calendar/schedule.
        
        Args:
            query: User's input query
            
        Returns:
            bool: True if query is calendar related
        """
        if not CALENDAR_AVAILABLE:
            return False
        
        query_lower = query.lower().strip()
        
        # Check all patterns
        all_patterns = (
            self.upcoming_patterns +
            self.create_patterns +
            self.free_time_patterns +
            self.specific_time_patterns +
            self.reminder_patterns
        )
        
        for pattern in all_patterns:
            if re.search(pattern, query_lower):
                return True
        
        # Check for calendar keywords
        calendar_keywords = [
            "calendar", "schedule", "meeting", "appointment",
            "event", "agenda", "plan", "book", "reserve"
        ]
        
        for keyword in calendar_keywords:
            if keyword in query_lower:
                return True
        
        return False
    
    def execute(self, query: str, context: Optional[Dict[str, Any]] = None) -> str:
        """
        Handle calendar-related queries.
        
        Args:
            query: User's query
            context: Optional context information (including user_id)
            
        Returns:
            str: Calendar response
        """
        if not CALENDAR_AVAILABLE:
            return "I'm sorry, the calendar integration is not available. Please configure Google Calendar first."
        
        try:
            # Extract user_id from context or default to 1 for testing
            user_id = context.get('user_id', 1) if context else 1
            
            # Get calendar client
            client = get_calendar_client()
            
            # Check if user is authenticated
            if not client.is_authenticated(user_id):
                auth_status = client.get_auth_status(user_id)
                if not auth_status.get('authenticated'):
                    return (
                        "I notice you're not connected to Google Calendar. "
                        "To use calendar features, please authenticate first. "
                        "You can do this in the settings/integrations page."
                    )
            
            query_lower = query.lower()
            
            # Determine intent
            if self._matches_patterns(query_lower, self.upcoming_patterns):
                return self._handle_upcoming_events(query_lower, user_id)
            elif self._matches_patterns(query_lower, self.create_patterns):
                return self._handle_create_event(query_lower, user_id, context)
            elif self._matches_patterns(query_lower, self.free_time_patterns):
                return self._handle_free_time(query_lower, user_id)
            elif self._matches_patterns(query_lower, self.specific_time_patterns):
                return self._handle_specific_time(query_lower, user_id)
            elif self._matches_patterns(query_lower, self.reminder_patterns):
                return self._handle_reminders(query_lower, user_id)
            else:
                return self._handle_general_calendar(query_lower, user_id)
                
        except Exception as e:
            logger.error(f"Error in calendar skill: {str(e)}")
            return f"I'm having trouble accessing your calendar right now. Error: {str(e)}"
    
    def _matches_patterns(self, query: str, patterns: list) -> bool:
        """Check if query matches any pattern in the list."""
        for pattern in patterns:
            if re.search(pattern, query):
                return True
        return False
    
    def _handle_upcoming_events(self, query: str, user_id: int) -> str:
        """Handle queries about upcoming events."""
        # Parse time frame from query
        time_frame = "this week"
        for phrase in self.time_phrases:
            if phrase in query:
                time_frame = phrase
                break
        
        client = get_calendar_client()
        
        if "today" in query:
            events = client.get_todays_events(user_id)
            time_desc = "today"
        else:
            days_ahead = self.time_phrases.get(time_frame, 7)
            events = client.get_upcoming_events(user_id, days_ahead=days_ahead)
            time_desc = time_frame.replace("this ", "").replace("next ", "")
        
        if not events:
            return f"You have no events scheduled {time_desc}."
        
        # Format response
        event_count = len(events)
        response = f"You have {event_count} event{'s' if event_count > 1 else ''} {time_desc}:\n\n"
        
        for i, event in enumerate(events[:5], 1):  # Limit to 5 events
            summary = event.get('summary', 'Untitled Event')
            start_time = event.get('start', 'Time not specified')
            
            # Format time nicely
            if isinstance(start_time, str) and 'T' in start_time:
                dt = datetime.fromisoformat(start_time.replace('Z', '+00:00'))
                time_str = dt.strftime("%I:%M %p")
                response += f"{i}. {summary} at {time_str}\n"
            else:
                response += f"{i}. {summary}\n"
        
        if event_count > 5:
            response += f"\n... and {event_count - 5} more events."
        
        return response
    
    def _handle_create_event(self, query: str, user_id: int, context: Optional[Dict] = None) -> str:
        """Handle event creation queries."""
        # Extract event details from query
        # This is a simplified version - in production, you'd use NLP parsing
        # For now, use quick add if possible
        
        # Try to extract time phrases
        time_info = None
        for phrase in self.time_phrases:
            if phrase in query:
                time_info = phrase
                break
        
        # Try to extract event title
        title_match = re.search(r"(?:create|schedule|add) (?:a |an )?(.+?)(?: (?:at|on) |$)", query)
        if title_match:
            event_title = title_match.group(1)
        else:
            event_title = "New Event"
        
        client = get_calendar_client()
        
        # For simple events, try quick add
        if time_info and "quick" not in query:
            quick_text = f"{event_title} {time_info}"
            try:
                event = client.quick_add_event(user_id, quick_text)
                return f"I've scheduled '{event_title}' for {time_info}. The event has been added to your calendar."
            except Exception:
                # Quick add failed, provide instructions
                pass
        
        # If quick add fails or query is complex
        return (
            f"I can help you create a calendar event. To add '{event_title}', "
            "I'll need some more details:\n"
            "1. What date and time should it be?\n"
            "2. How long should it last?\n"
            "3. Who should be invited?\n"
            "\n"
            "You can also say something like: "
            "'Schedule a meeting with John tomorrow at 3pm for 1 hour'"
        )
    
    def _handle_free_time(self, query: str, user_id: int) -> str:
        """Handle free time queries."""
        client = get_calendar_client()
        
        # Get today's events
        events = client.get_todays_events(user_id)
        
        if not events:
            return "You have no events scheduled today. You're completely free!"
        
        # Sort events by start time
        sorted_events = sorted(
            events,
            key=lambda e: e.get('start', '') if isinstance(e.get('start'), str) else ''
        )
        
        # Find gaps (simplified logic)
        busy_periods = []
        for event in sorted_events:
            start = event.get('start')
            end = event.get('end')
            if start and end:
                busy_periods.append((start, end))
        
        if len(busy_periods) < 2:
            return f"You have {len(events)} event{'s' if len(events) > 1 else ''} today. Check your calendar for specific times."
        
        # Find first significant gap (over 30 minutes)
        free_times = []
        for i in range(len(busy_periods) - 1):
            end_current = busy_periods[i][1]
            start_next = busy_periods[i + 1][0]
            
            if isinstance(end_current, str) and isinstance(start_next, str):
                try:
                    end_dt = datetime.fromisoformat(end_current.replace('Z', '+00:00'))
                    start_dt = datetime.fromisoformat(start_next.replace('Z', '+00:00'))
                    gap_minutes = (start_dt - end_dt).total_seconds() / 60
                    
                    if gap_minutes > 30:
                        free_times.append({
                            'start': end_dt.strftime("%I:%M %p"),
                            'end': start_dt.strftime("%I:%M %p"),
                            'duration': f"{int(gap_minutes)} minutes"
                        })
                except ValueError:
                    continue
        
        if not free_times:
            return "You have a busy schedule today with no significant free gaps."
        
        response = "Here are some free times in your schedule today:\n\n"
        for i, free_time in enumerate(free_times[:3], 1):
            response += f"{i}. {free_time['start']} to {free_time['end']} ({free_time['duration']})\n"
        
        return response
    
    def _handle_specific_time(self, query: str, user_id: int) -> str:
        """Handle queries about specific times."""
        # Extract the time/day from query
        time_match = re.search(self.specific_time_patterns[0], query)
        if time_match:
            time_str = time_match.group(1)
        else:
            time_str = "today"
        
        client = get_calendar_client()
        
        # Parse time string
        if "today" in time_str.lower():
            events = client.get_todays_events(user_id)
            time_desc = "today"
        elif "tomorrow" in time_str.lower():
            tomorrow = datetime.utcnow() + timedelta(days=1)
            events = client.list_events(
                user_id=user_id,
                time_min=datetime(tomorrow.year, tomorrow.month, tomorrow.day, 0, 0, 0),
                time_max=datetime(tomorrow.year, tomorrow.month, tomorrow.day, 23, 59, 59)
            )
            time_desc = "tomorrow"
        else:
            # Check for day of week
            for day_name, day_num in self.days_of_week.items():
                if day_name in time_str.lower():
                    # Find next occurrence of that day
                    today = datetime.utcnow()
                    days_ahead = (day_num - today.weekday()) % 7
                    target_date = today + timedelta(days=days_ahead)
                    
                    events = client.list_events(
                        user_id=user_id,
                        time_min=datetime(target_date.year, target_date.month, target_date.day, 0, 0, 0),
                        time_max=datetime(target_date.year, target_date.month, target_date.day, 23, 59, 59)
                    )
                    time_desc = day_name
                    break
            else:
                # Default to searching
                events = client.search_events(user_id, time_str)
                time_desc = f"matching '{time_str}'"
        
        if not events:
            return f"You have no events scheduled {time_desc}."
        
        event_count = len(events)
        response = f"You have {event_count} event{'s' if event_count > 1 else ''} {time_desc}:\n\n"
        
        for i, event in enumerate(events[:5], 1):
            summary = event.get('summary', 'Untitled Event')
            start_time = event.get('start', '')
            
            if isinstance(start_time, str) and 'T' in start_time:
                dt = datetime.fromisoformat(start_time.replace('Z', '+00:00'))
                time_str = dt.strftime("%I:%M %p")
                response += f"{i}. {summary} at {time_str}\n"
            else:
                response += f"{i}. {summary} (all day)\n"
        
        return response
    
    def _handle_reminders(self, query: str, user_id: int) -> str:
        """Handle reminder-related queries."""
        # For now, provide instructions for setting reminders
        return (
            "I can help you set reminders through your calendar. "
            "You can say things like:\n"
            "\n"
            "1. 'Set a reminder to call John at 3pm'\n"
            "2. 'Remind me about the meeting tomorrow'\n"
            "3. 'Create a reminder for my doctor's appointment'\n"
            "\n"
            "For now, I'll add these as calendar events with reminders. "
            "In the future, I'll support dedicated reminder features."
        )
    
    def _handle_general_calendar(self, query: str, user_id: int) -> str:
        """Handle general calendar queries."""
        client = get_calendar_client()
        
        # Get today's events as default
        events = client.get_todays_events(user_id)
        
        if events:
            event_count = len(events)
            response = f"You have {event_count} event{'s' if event_count > 1 else ''} today.\n\n"
            
            for i, event in enumerate(events[:3], 1):
                summary = event.get('summary', 'Untitled Event')
                start_time = event.get('start', '')
                
                if isinstance(start_time, str) and 'T' in start_time:
                    dt = datetime.fromisoformat(start_time.replace('Z', '+00:00'))
                    time_str = dt.strftime("%I:%M %p")
                    response += f"{i}. {summary} at {time_str}\n"
                else:
                    response += f"{i}. {summary} (all day)\n"
            
            if event_count > 3:
                response += f"\n... and {event_count - 3} more events."
            
            response += "\n\nI can help you:\n"
            response += "• Check your schedule for specific days\n"
            response += "• Create new events and meetings\n"
            response += "• Find free time in your calendar\n"
            response += "• Set reminders\n"
        else:
            response = "You have no events scheduled today. You're free!\n\n"
            response += "I can help you schedule events, check your availability, "
            response += "or set reminders. Just let me know what you need."
        
        return response
    
    def get_info(self) -> Dict[str, Any]:
        """Get enhanced skill information."""
        base_info = super().get_info()
        
        features = [
            "Check upcoming events and schedule",
            "Create calendar events using natural language",
            "Find free time slots in your calendar",
            "Search events by time or keyword",
            "Set reminders (through calendar events)",
            "Google Calendar integration"
        ]
        
        base_info.update({
            "version": "1.0",
            "features": features,
            "integrations": ["Google Calendar"],
            "calendar_available": CALENDAR_AVAILABLE
        })
        
        return base_info


# Create skill instance
calendar_skill = CalendarSkill()