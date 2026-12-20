"""
Entity Extraction and Topic Tracking for JARVIS v2.0

Extracts entities (people, places, dates, organizations) and tracks conversation topics
using LLM-based natural language understanding.

Features:
- Named entity recognition (NER)
- Topic identification and tracking
- Entity relationship mapping
- Temporal entity tracking (mentions over time)
"""

import logging
from typing import List, Dict, Optional, Set
from datetime import datetime
import ollama
from config import settings
import json
import re

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class EntityExtractor:
    """
    Extracts and tracks entities and topics from conversations.
    """
    
    def __init__(self, model: str = None):
        """
        Initialize the entity extractor.
        
        Args:
            model: Ollama model to use (defaults to config)
        """
        self.client = ollama.Client(host=settings.OLLAMA_HOST)
        self.model = model or settings.OLLAMA_MODEL
        
        # Entity extraction prompt
        self.entity_prompt = """Extract all named entities from the following text and categorize them.

Categories:
- PERSON: Names of people
- PLACE: Locations, cities, countries, addresses
- ORGANIZATION: Companies, institutions, teams
- DATE: Dates, times, temporal references
- TECHNOLOGY: Software, hardware, programming languages, tools
- EVENT: Named events, meetings, conferences
- CONCEPT: Abstract concepts, ideas, topics being discussed

Text:
{text}

Return your response as a JSON object with categories as keys and lists of entities as values.
Example: {{"PERSON": ["John Doe"], "PLACE": ["New York"], "TECHNOLOGY": ["Python"]}}

ENTITIES (JSON only):"""

        # Topic extraction prompt
        self.topic_prompt = """Identify the main topics and themes discussed in the following text.

Text:
{text}

List 2-5 main topics as a comma-separated list.
Focus on the core subjects, not minor details.

TOPICS:"""

        # Entity relationship prompt
        self.relationship_prompt = """Analyze the relationships between entities in the following text.

Text:
{text}

Entities:
{entities}

Describe how these entities relate to each other (e.g., "John works at Microsoft", "met in Paris").
Return as a JSON list of relationship objects with structure: {{"subject": "...", "relation": "...", "object": "..."}}

RELATIONSHIPS (JSON only):"""
    
    def extract_entities(self, text: str) -> Dict[str, List[str]]:
        """
        Extract named entities from text.
        
        Args:
            text: Input text
            
        Returns:
            dict: Categorized entities
        """
        try:
            if not text or len(text.strip()) < 10:
                return {}
            
            prompt = self.entity_prompt.format(text=text)
            
            logger.info(f"Extracting entities from text: {text[:100]}...")
            
            response = self.client.chat(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are an expert at named entity recognition. Always return valid JSON."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                options={
                    "temperature": 0.1,  # Low temperature for consistent extraction
                    "num_predict": 500,
                }
            )
            
            result_text = response['message']['content'].strip()
            
            # Try to parse JSON from response
            entities = self._parse_json_response(result_text)
            
            if not entities:
                # Fallback: try to extract from text format
                entities = self._parse_text_entities(result_text)
            
            # Clean and deduplicate entities
            cleaned_entities = {}
            for category, items in entities.items():
                if items:
                    # Remove duplicates while preserving order
                    unique_items = []
                    seen = set()
                    for item in items:
                        item_lower = item.lower()
                        if item_lower not in seen:
                            seen.add(item_lower)
                            unique_items.append(item)
                    cleaned_entities[category] = unique_items
            
            logger.info(f"Extracted entities: {cleaned_entities}")
            return cleaned_entities
            
        except Exception as e:
            logger.error(f"Error extracting entities: {e}")
            return {}
    
    def extract_topics(self, text: str) -> List[str]:
        """
        Extract main topics from text.
        
        Args:
            text: Input text
            
        Returns:
            list: Identified topics
        """
        try:
            if not text or len(text.strip()) < 10:
                return []
            
            prompt = self.topic_prompt.format(text=text)
            
            logger.info(f"Extracting topics from text: {text[:100]}...")
            
            response = self.client.chat(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You identify key topics and themes clearly and concisely."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                options={
                    "temperature": 0.3,
                    "num_predict": 200,
                }
            )
            
            topics_text = response['message']['content'].strip()
            
            # Parse topics (comma-separated or line-separated)
            topics = []
            
            # Try comma separation first
            if ',' in topics_text:
                topics = [t.strip() for t in topics_text.split(',')]
            else:
                # Try newline separation
                topics = [t.strip() for t in topics_text.split('\n') if t.strip()]
            
            # Clean up topics (remove numbering, bullets, etc.)
            cleaned_topics = []
            for topic in topics:
                # Remove leading numbers, bullets, dashes
                topic = re.sub(r'^[\d\-\•\*\.\)]+\s*', '', topic)
                topic = topic.strip()
                if topic and len(topic) > 2:
                    cleaned_topics.append(topic)
            
            logger.info(f"Extracted topics: {cleaned_topics}")
            return cleaned_topics[:5]  # Limit to top 5
            
        except Exception as e:
            logger.error(f"Error extracting topics: {e}")
            return []
    
    def extract_entity_relationships(
        self, 
        text: str, 
        entities: Dict[str, List[str]]
    ) -> List[Dict[str, str]]:
        """
        Extract relationships between entities.
        
        Args:
            text: Source text
            entities: Extracted entities
            
        Returns:
            list: Relationship triples
        """
        try:
            if not entities or not text:
                return []
            
            # Flatten entities for prompt
            entity_list = []
            for category, items in entities.items():
                entity_list.extend(items)
            
            if not entity_list:
                return []
            
            prompt = self.relationship_prompt.format(
                text=text,
                entities=", ".join(entity_list[:20])  # Limit for token efficiency
            )
            
            logger.info("Extracting entity relationships...")
            
            response = self.client.chat(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You analyze entity relationships and return valid JSON."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                options={
                    "temperature": 0.2,
                    "num_predict": 400,
                }
            )
            
            result_text = response['message']['content'].strip()
            
            # Try to parse JSON
            relationships = self._parse_json_response(result_text)
            
            if isinstance(relationships, list):
                return relationships[:10]  # Limit relationships
            
            return []
            
        except Exception as e:
            logger.error(f"Error extracting relationships: {e}")
            return []
    
    def track_conversation_entities(
        self, 
        messages: List[Dict[str, str]]
    ) -> Dict[str, any]:
        """
        Track entities across an entire conversation.
        
        Args:
            messages: Conversation messages
            
        Returns:
            dict: Aggregated entity information
        """
        try:
            all_entities = {}
            all_topics = []
            
            # Process messages in chunks to avoid token limits
            user_messages = [m for m in messages if m.get('role') == 'user']
            
            for message in user_messages:
                content = message.get('content', '')
                
                # Extract entities
                entities = self.extract_entities(content)
                
                # Merge entities
                for category, items in entities.items():
                    if category not in all_entities:
                        all_entities[category] = {}
                    
                    for item in items:
                        # Track frequency
                        if item not in all_entities[category]:
                            all_entities[category][item] = {
                                "count": 0,
                                "first_seen": message.get('timestamp', datetime.now().isoformat()),
                                "last_seen": message.get('timestamp', datetime.now().isoformat())
                            }
                        
                        all_entities[category][item]["count"] += 1
                        all_entities[category][item]["last_seen"] = message.get(
                            'timestamp', 
                            datetime.now().isoformat()
                        )
            
            # Extract topics from full conversation sample
            # Use first and last few messages for topic extraction
            sample_messages = user_messages[:5] + user_messages[-5:]
            conversation_sample = " ".join([m.get('content', '') for m in sample_messages])
            
            if len(conversation_sample) > 50:
                all_topics = self.extract_topics(conversation_sample)
            
            # Sort entities by frequency
            sorted_entities = {}
            for category, items in all_entities.items():
                sorted_items = sorted(
                    items.items(),
                    key=lambda x: x[1]["count"],
                    reverse=True
                )
                sorted_entities[category] = dict(sorted_items[:10])  # Top 10 per category
            
            return {
                "entities": sorted_entities,
                "topics": all_topics,
                "entity_count": sum(len(items) for items in sorted_entities.values()),
                "topic_count": len(all_topics)
            }
            
        except Exception as e:
            logger.error(f"Error tracking conversation entities: {e}")
            return {
                "entities": {},
                "topics": [],
                "entity_count": 0,
                "topic_count": 0
            }
    
    def _parse_json_response(self, text: str) -> any:
        """
        Parse JSON from LLM response.
        
        Args:
            text: Response text
            
        Returns:
            Parsed JSON or None
        """
        try:
            # Try direct parse
            return json.loads(text)
        except:
            pass
        
        try:
            # Try to extract JSON from markdown code blocks
            json_match = re.search(r'```(?:json)?\s*(\{.*?\}|\[.*?\])\s*```', text, re.DOTALL)
            if json_match:
                return json.loads(json_match.group(1))
        except:
            pass
        
        try:
            # Try to find JSON object in text
            json_match = re.search(r'(\{.*\}|\[.*\])', text, re.DOTALL)
            if json_match:
                return json.loads(json_match.group(1))
        except:
            pass
        
        return None
    
    def _parse_text_entities(self, text: str) -> Dict[str, List[str]]:
        """
        Fallback parser for non-JSON entity responses.
        
        Args:
            text: Response text
            
        Returns:
            dict: Parsed entities
        """
        entities = {}
        current_category = None
        
        for line in text.split('\n'):
            line = line.strip()
            
            # Check if line is a category header
            if line and ':' in line and line.split(':')[0].isupper():
                parts = line.split(':', 1)
                category = parts[0].strip()
                
                if category in ['PERSON', 'PLACE', 'ORGANIZATION', 'DATE', 'TECHNOLOGY', 'EVENT', 'CONCEPT']:
                    current_category = category
                    entities[current_category] = []
                    
                    # Check if items are on the same line
                    if len(parts) > 1 and parts[1].strip():
                        items = [i.strip() for i in parts[1].split(',')]
                        entities[current_category].extend(items)
            
            # Check if line is a list item
            elif current_category and line.startswith(('-', '•', '*')):
                item = line.lstrip('-•* ').strip()
                if item:
                    entities[current_category].append(item)
        
        return entities


# Global entity extractor instance
entity_extractor = EntityExtractor()
