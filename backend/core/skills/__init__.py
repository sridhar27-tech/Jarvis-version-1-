"""
JARVIS Skills Module
Collection of all available skills.
"""

from .greet import greet_skill
from .time_skill import time_skill
from .web_search import web_search_skill
from .calendar_skill import calendar_skill
from .weather_skill import weather_skill

# List of all available skills
ALL_SKILLS = [
    greet_skill,
    time_skill,
    web_search_skill,
    calendar_skill,
    weather_skill
]

def get_skill_for_query(query: str):
    """
    Find the appropriate skill for a given query.
    
    Args:
        query: User's input query
        
    Returns:
        BaseSkill or None: Matching skill or None
    """
    for skill in ALL_SKILLS:
        if skill.enabled and skill.can_handle(query):
            return skill
    return None

def get_all_skills():
    """Get list of all skills"""
    return ALL_SKILLS

def get_skills_info():
    """Get information about all skills"""
    return [skill.get_info() for skill in ALL_SKILLS]
