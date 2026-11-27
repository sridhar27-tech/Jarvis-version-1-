"""
JARVIS Web Search Skill
Handles web search queries using DuckDuckGo.
"""

from .base_skill import BaseSkill
from typing import Optional, Dict, Any
from duckduckgo_search import DDGS
from config import settings
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class WebSearchSkill(BaseSkill):
    """Skill for performing web searches"""
    
    def __init__(self):
        """Initialize web search skill"""
        super().__init__()
        
        self.search_keywords = [
            "search", "find", "look up", "google",
            "search for", "find information about",
            "tell me about", "what is", "who is",
            "where is", "how to", "look for"
        ]
        
        self.ddgs = DDGS()
    
    def can_handle(self, query: str) -> bool:
        """
        Check if query is a search request.
        
        Args:
            query: User's input query
            
        Returns:
            bool: True if query is a search request
        """
        query_lower = query.lower().strip()
        
        # Check for explicit search keywords
        for keyword in self.search_keywords:
            if keyword in query_lower:
                return True
        
        # Check for question patterns
        question_patterns = [
            "what is", "what are", "who is", "who are",
            "where is", "where are", "when is", "when are",
            "how to", "how do", "why is", "why are"
        ]
        
        for pattern in question_patterns:
            if query_lower.startswith(pattern):
                return True
        
        return False
    
    def execute(self, query: str, context: Optional[Dict[str, Any]] = None) -> str:
        """
        Perform web search and return results.
        
        Args:
            query: User's search query
            context: Optional context information
            
        Returns:
            str: Formatted search results
        """
        try:
            # Clean up the query
            search_query = self._clean_query(query)
            
            logger.info(f"Performing web search for: {search_query}")
            
            # Perform search using DuckDuckGo
            results = self.ddgs.text(
                search_query,
                max_results=settings.WEB_SEARCH_MAX_RESULTS
            )
            
            if not results:
                return f"I couldn't find any results for '{search_query}'. Try rephrasing your query."
            
            # Format results
            response = self._format_results(search_query, results)
            return response
            
        except Exception as e:
            logger.error(f"Web search error: {e}")
            return f"I encountered an error while searching: {str(e)}"
    
    def _clean_query(self, query: str) -> str:
        """
        Clean and extract the actual search query.
        
        Args:
            query: Original query
            
        Returns:
            str: Cleaned search query
        """
        query_lower = query.lower()
        
        # Remove common prefixes
        prefixes_to_remove = [
            "search for ", "search ", "find ", "look up ",
            "google ", "tell me about ", "what is ", "who is ",
            "where is ", "when is ", "how to ", "look for "
        ]
        
        for prefix in prefixes_to_remove:
            if query_lower.startswith(prefix):
                query = query[len(prefix):]
                break
        
        return query.strip()
    
    def _format_results(self, query: str, results: list) -> str:
        """
        Format search results into a readable response.
        
        Args:
            query: Search query
            results: List of search results
            
        Returns:
            str: Formatted response
        """
        response_parts = [f"Here's what I found about '{query}':\n"]
        
        for idx, result in enumerate(results[:settings.WEB_SEARCH_MAX_RESULTS], 1):
            title = result.get('title', 'No title')
            snippet = result.get('body', 'No description available')
            url = result.get('href', '')
            
            response_parts.append(f"\n{idx}. {title}")
            response_parts.append(f"   {snippet}")
            if url:
                response_parts.append(f"   Source: {url}")
        
        response_parts.append("\n\nWould you like more information about any of these results?")
        
        return "\n".join(response_parts)
    
    def search_news(self, query: str) -> str:
        """
        Search for news articles.
        
        Args:
            query: Search query
            
        Returns:
            str: Formatted news results
        """
        try:
            results = self.ddgs.news(query, max_results=5)
            
            if not results:
                return f"I couldn't find any news about '{query}'."
            
            response_parts = [f"Latest news about '{query}':\n"]
            
            for idx, article in enumerate(results, 1):
                title = article.get('title', 'No title')
                date = article.get('date', 'Unknown date')
                url = article.get('url', '')
                
                response_parts.append(f"\n{idx}. {title}")
                response_parts.append(f"   Date: {date}")
                if url:
                    response_parts.append(f"   Link: {url}")
            
            return "\n".join(response_parts)
            
        except Exception as e:
            logger.error(f"News search error: {e}")
            return f"Error searching news: {str(e)}"

# Create skill instance
web_search_skill = WebSearchSkill()
