"""
RSS Feed Aggregator for JARVIS v2.0

Provides RSS feed parsing and aggregation:
- Fetch and parse RSS/Atom feeds
- Multi-feed aggregation
- Feed caching
- Article extraction
- Publication date parsing
"""

import logging
from typing import Optional, Dict, Any, List
from datetime import datetime
import xml.etree.ElementTree as ET
import requests
from fastapi import HTTPException

logger = logging.getLogger(__name__)


class RSSClient:
    """
    RSS feed aggregator for JARVIS.
    
    Handles RSS/Atom feed parsing and article aggregation.
    """
    
    def __init__(self):
        """Initialize RSS client."""
        self._feed_cache: Dict[str, Dict[str, Any]] = {}
        logger.info("RSS client initialized")
    
    def fetch_feed(self, feed_url: str, max_items: int = 20) -> Dict[str, Any]:
        """
        Fetch and parse RSS/Atom feed.
        
        Args:
            feed_url: URL of the RSS/Atom feed
            max_items: Maximum number of items to return
            
        Returns:
            Parsed feed data
            
        Raises:
            HTTPException: If feed fetch or parse fails
        """
        try:
            # Fetch feed
            response = requests.get(feed_url, timeout=15)
            response.raise_for_status()
            
            # Parse XML
            root = ET.fromstring(response.content)
            
            # Determine feed type (RSS or Atom)
            if root.tag == '{http://www.w3.org/2005/Atom}feed':
                return self._parse_atom_feed(root, feed_url, max_items)
            elif root.tag == 'rss' or root.find('channel') is not None:
                return self._parse_rss_feed(root, feed_url, max_items)
            else:
                raise ValueError("Unknown feed format")
                
        except requests.RequestException as e:
            logger.error(f"Failed to fetch RSS feed: {str(e)}")
            raise HTTPException(
                status_code=500,
                detail=f"Failed to fetch RSS feed: {str(e)}"
            )
        except ET.ParseError as e:
            logger.error(f"Failed to parse RSS feed: {str(e)}")
            raise HTTPException(
                status_code=500,
                detail=f"Failed to parse RSS feed: {str(e)}"
            )
        except Exception as e:
            logger.error(f"RSS feed error: {str(e)}")
            raise HTTPException(
                status_code=500,
                detail=f"RSS feed error: {str(e)}"
            )
    
    def _parse_rss_feed(self, root: ET.Element, feed_url: str, max_items: int) -> Dict[str, Any]:
        """Parse RSS 2.0 feed."""
        channel = root.find('channel')
        if channel is None:
            raise ValueError("Invalid RSS feed: no channel element")
        
        # Extract feed metadata
        feed_data = {
            'url': feed_url,
            'title': self._get_text(channel, 'title') or 'Unknown',
            'description': self._get_text(channel, 'description') or '',
            'link': self._get_text(channel, 'link') or '',
            'language': self._get_text(channel, 'language') or 'en',
            'last_updated': datetime.utcnow().isoformat(),
            'type': 'rss',
            'items': []
        }
        
        # Extract items
        items = channel.findall('item')
        for item in items[:max_items]:
            article = {
                'title': self._get_text(item, 'title') or 'No title',
                'link': self._get_text(item, 'link') or '',
                'description': self._get_text(item, 'description') or '',
                'author': self._get_text(item, 'author') or self._get_text(item, '{http://purl.org/dc/elements/1.1/}creator') or '',
                'published': self._get_text(item, 'pubDate') or '',
                'categories': [cat.text for cat in item.findall('category') if cat.text],
                'guid': self._get_text(item, 'guid') or ''
            }
            
            feed_data['items'].append(article)
        
        return feed_data
    
    def _parse_atom_feed(self, root: ET.Element, feed_url: str, max_items: int) -> Dict[str, Any]:
        """Parse Atom feed."""
        ns = {'atom': 'http://www.w3.org/2005/Atom'}
        
        # Extract feed metadata
        feed_data = {
            'url': feed_url,
            'title': self._get_text(root, 'atom:title', ns) or 'Unknown',
            'description': self._get_text(root, 'atom:subtitle', ns) or '',
            'link': '',
            'language': 'en',
            'last_updated': datetime.utcnow().isoformat(),
            'type': 'atom',
            'items': []
        }
        
        # Get feed link
        link_elem = root.find('atom:link[@rel="alternate"]', ns)
        if link_elem is not None:
            feed_data['link'] = link_elem.get('href', '')
        
        # Extract entries
        entries = root.findall('atom:entry', ns)
        for entry in entries[:max_items]:
            # Get entry link
            link_elem = entry.find('atom:link[@rel="alternate"]', ns)
            link = link_elem.get('href', '') if link_elem is not None else ''
            
            # Get author
            author_elem = entry.find('atom:author/atom:name', ns)
            author = author_elem.text if author_elem is not None and author_elem.text else ''
            
            # Get published/updated date
            published = self._get_text(entry, 'atom:published', ns) or self._get_text(entry, 'atom:updated', ns) or ''
            
            # Get summary or content
            summary = self._get_text(entry, 'atom:summary', ns) or self._get_text(entry, 'atom:content', ns) or ''
            
            article = {
                'title': self._get_text(entry, 'atom:title', ns) or 'No title',
                'link': link,
                'description': summary,
                'author': author,
                'published': published,
                'categories': [cat.get('term', '') for cat in entry.findall('atom:category', ns)],
                'guid': self._get_text(entry, 'atom:id', ns) or ''
            }
            
            feed_data['items'].append(article)
        
        return feed_data
    
    def _get_text(self, element: ET.Element, tag: str, namespaces: Optional[Dict] = None) -> Optional[str]:
        """Safely get text from XML element."""
        try:
            if namespaces:
                elem = element.find(tag, namespaces)
            else:
                elem = element.find(tag)
            
            if elem is not None and elem.text:
                return elem.text.strip()
            return None
        except:
            return None
    
    def aggregate_feeds(self, feed_urls: List[str], max_items_per_feed: int = 10) -> List[Dict[str, Any]]:
        """
        Aggregate multiple RSS feeds.
        
        Args:
            feed_urls: List of feed URLs
            max_items_per_feed: Maximum items per feed
            
        Returns:
            List of all articles from all feeds
        """
        all_articles = []
        
        for feed_url in feed_urls:
            try:
                feed_data = self.fetch_feed(feed_url, max_items_per_feed)
                
                # Add feed info to each article
                for article in feed_data['items']:
                    article['feed_title'] = feed_data['title']
                    article['feed_url'] = feed_url
                    all_articles.append(article)
                    
            except Exception as e:
                logger.error(f"Failed to fetch feed {feed_url}: {str(e)}")
                continue
        
        # Sort by published date (newest first)
        # Note: This is simplified - proper date parsing would be needed for production
        all_articles.sort(key=lambda x: x.get('published', ''), reverse=True)
        
        return all_articles


# Global client instance
_rss_client: Optional[RSSClient] = None


def get_rss_client() -> RSSClient:
    """Get or create the global RSS client."""
    global _rss_client
    if _rss_client is None:
        _rss_client = RSSClient()
    return _rss_client
