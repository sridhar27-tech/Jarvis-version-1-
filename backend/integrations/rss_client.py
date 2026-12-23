"""
RSS Feed Aggregator for JARVIS v2.0

Provides RSS feed parsing and aggregation:
- RSS/Atom feed parsing
- Multiple feed management
- Article extraction and summarization
- Feed caching for performance
- Integration with JARVIS user system
"""

import logging
from typing import Optional, Dict, Any, List
from datetime import datetime
import hashlib

try:
    import feedparser
    FEEDPARSER_AVAILABLE = True
except ImportError:
    FEEDPARSER_AVAILABLE = False
    logging.warning("feedparser not installed. Install with: pip install feedparser")

from fastapi import HTTPException

logger = logging.getLogger(__name__)


class RSSClient:
    """RSS Feed aggregator client for JARVIS."""
    
    def __init__(self):
        """Initialize RSS client."""
        if not FEEDPARSER_AVAILABLE:
            logger.warning("feedparser not available. RSS functionality disabled.")
        
        # Feed cache (url -> parsed_data)
        self._feed_cache: Dict[str, Dict] = {}
        
        logger.info("RSS client initialized")
    
    def is_available(self) -> bool:
        """Check if RSS client is available."""
        return FEEDPARSER_AVAILABLE
    
    def parse_feed(self, url: str, force_refresh: bool = False) -> Dict[str, Any]:
        """
        Parse an RSS/Atom feed from URL.
        
        Args:
            url: Feed URL
            force_refresh: Force refresh bypassing cache
            
        Returns:
            Parsed feed data
            
        Raises:
            HTTPException: If parsing fails
        """
        if not FEEDPARSER_AVAILABLE:
            raise HTTPException(
                status_code=503,
                detail="RSS functionality not available. Install feedparser."
            )
        
        # Check cache
        if not force_refresh and url in self._feed_cache:
            cached = self._feed_cache[url]
            # Return cache if less than 15 minutes old
            if (datetime.utcnow() - cached['cached_at']).seconds < 900:
                logger.info(f"Returning cached feed for {url}")
                return cached['data']
        
        try:
            # Parse feed
            feed = feedparser.parse(url)
            
            # Check for errors
            if feed.bozo and not feed.entries:
                raise Exception(f"Failed to parse feed: {feed.bozo_exception}")
            
            # Format feed data
            formatted_data = self._format_feed(feed, url)
            
            # Cache the result
            self._feed_cache[url] = {
                'data': formatted_data,
                'cached_at': datetime.utcnow()
            }
            
            logger.info(f"Parsed feed: {url} ({len(formatted_data['entries'])} entries)")
            return formatted_data
            
        except Exception as e:
            logger.error(f"Failed to parse RSS feed {url}: {str(e)}")
            raise HTTPException(
                status_code=400,
                detail=f"Failed to parse feed: {str(e)}"
            )
    
    def _format_feed(self, feed, url: str) -> Dict[str, Any]:
        """Format parsed feed data."""
        return {
            'url': url,
            'title': feed.feed.get('title', 'Untitled Feed'),
            'description': feed.feed.get('description', ''),
            'link': feed.feed.get('link', ''),
            'updated': feed.feed.get('updated', ''),
            'language': feed.feed.get('language', ''),
            'entry_count': len(feed.entries),
            'entries': [
                self._format_entry(entry)
                for entry in feed.entries
            ]
        }
    
    def _format_entry(self, entry) -> Dict[str, Any]:
        """Format a feed entry."""
        # Extract publication date
        pub_date = None
        for date_field in ['published', 'updated', 'created']:
            if hasattr(entry, date_field):
                pub_date = getattr(entry, date_field)
                break
        
        # Extract content
        content = ''
        if hasattr(entry, 'content'):
            content = entry.content[0].value if entry.content else ''
        elif hasattr(entry, 'summary'):
            content = entry.summary
        elif hasattr(entry, 'description'):
            content = entry.description
        
        # Generate entry ID
        entry_id = entry.get('id', entry.get('link', hashlib.md5(content.encode()).hexdigest()))
        
        return {
            'id': entry_id,
            'title': entry.get('title', 'Untitled'),
            'link': entry.get('link', ''),
            'author': entry.get('author', ''),
            'published': pub_date,
            'summary': entry.get('summary', '')[:500],  # Limit summary length
            'content': content[:2000],  # Limit content length
            'tags': [tag.term for tag in entry.get('tags', [])],
        }
    
    def get_latest_entries(self, url: str, count: int = 10) -> List[Dict[str, Any]]:
        """
        Get latest entries from a feed.
        
        Args:
            url: Feed URL
            count: Number of entries to return
            
        Returns:
            List of latest entries
        """
        feed_data = self.parse_feed(url)
        return feed_data['entries'][:count]
    
    def aggregate_feeds(self, urls: List[str], count_per_feed: int = 5) -> Dict[str, Any]:
        """
        Aggregate entries from multiple feeds.
        
        Args:
            urls: List of feed URLs
            count_per_feed: Number of entries per feed
            
        Returns:
            Aggregated feed data
        """
        aggregated_entries = []
        feed_info = []
        
        for url in urls:
            try:
                feed_data = self.parse_feed(url)
                
                feed_info.append({
                    'url': url,
                    'title': feed_data['title'],
                    'entry_count': len(feed_data['entries'][:count_per_feed])
                })
                
                # Add entries with feed source
                for entry in feed_data['entries'][:count_per_feed]:
                    entry_with_source = entry.copy()
                    entry_with_source['feed_title'] = feed_data['title']
                    entry_with_source['feed_url'] = url
                    aggregated_entries.append(entry_with_source)
                    
            except Exception as e:
                logger.error(f"Failed to aggregate feed {url}: {str(e)}")
                feed_info.append({
                    'url': url,
                    'error': str(e)
                })
        
        # Sort by published date (newest first)
        aggregated_entries.sort(
            key=lambda x: x.get('published', ''),
            reverse=True
        )
        
        return {
            'total_entries': len(aggregated_entries),
            'feeds': feed_info,
            'entries': aggregated_entries
        }


# Global client instance
_rss_client: Optional[RSSClient] = None


def get_rss_client() -> RSSClient:
    """Get or create the global RSS client."""
    global _rss_client
    if _rss_client is None:
        _rss_client = RSSClient()
    return _rss_client