"""
Context Engine for JARVIS v2.0
Handles conversation summarization, context management, and conversation understanding.

Features:
- Automatic conversation summarization
- Rolling summaries for long conversations
- Context compression for memory efficiency
- Conversation importance scoring
"""

import logging
from typing import List, Dict, Optional, Tuple
from datetime import datetime
import ollama
from config import settings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ContextEngine:
    """
    Manages conversation context, summarization, and memory compression.
    """
    
    def __init__(self, model: str = None):
        """
        Initialize the context engine.
        
        Args:
            model: Ollama model to use for summarization (defaults to config)
        """
        self.client = ollama.Client(host=settings.OLLAMA_HOST)
        self.model = model or settings.OLLAMA_MODEL
        
        # Summarization prompts
        self.summarization_prompt = """You are a conversation summarizer. Create a concise summary of the following conversation.

Focus on:
- Main topics discussed
- Key decisions or conclusions
- Important facts or information shared
- Action items or tasks mentioned

Keep the summary brief but comprehensive (2-4 sentences).

CONVERSATION:
{conversation}

SUMMARY:"""

        self.rolling_summary_prompt = """You are updating a conversation summary. Here is the previous summary and new messages.

Previous Summary:
{previous_summary}

New Messages:
{new_messages}

Create an UPDATED summary that incorporates the new information while maintaining context.
Keep it concise (2-4 sentences).

UPDATED SUMMARY:"""

        self.importance_scoring_prompt = """Rate the importance of this conversation on a scale of 1-10.

Consider:
- Complexity of topics
- Personal/sensitive information
- Action items or decisions
- Learning or problem-solving depth

Conversation Summary:
{summary}

Respond with just a number 1-10:"""

    def summarize_conversation(
        self, 
        messages: List[Dict[str, str]], 
        previous_summary: Optional[str] = None
    ) -> str:
        """
        Generate or update a conversation summary.
        
        Args:
            messages: List of message dicts with 'role' and 'content'
            previous_summary: Existing summary to update (for rolling summaries)
            
        Returns:
            str: Generated summary
        """
        try:
            if not messages:
                return ""
            
            # Format conversation for summarization
            conversation_text = self._format_conversation(messages)
            
            # Choose prompt based on whether we're updating an existing summary
            if previous_summary:
                prompt = self.rolling_summary_prompt.format(
                    previous_summary=previous_summary,
                    new_messages=conversation_text
                )
            else:
                prompt = self.summarization_prompt.format(
                    conversation=conversation_text
                )
            
            # Generate summary using LLM
            logger.info(f"Generating conversation summary for {len(messages)} messages...")
            
            response = self.client.chat(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are an expert at summarizing conversations concisely and accurately."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                options={
                    "temperature": 0.3,  # Lower temperature for more consistent summaries
                    "num_predict": 200,  # Limit summary length
                }
            )
            
            summary = response['message']['content'].strip()
            logger.info(f"Generated summary: {summary[:100]}...")
            
            return summary
            
        except Exception as e:
            logger.error(f"Error generating summary: {e}")
            return "Summary unavailable due to error."
    
    def should_summarize(
        self, 
        message_count: int, 
        last_summary_at: Optional[int] = None
    ) -> bool:
        """
        Determine if a conversation should be summarized.
        
        Args:
            message_count: Total messages in conversation
            last_summary_at: Message count when last summarized
            
        Returns:
            bool: Whether to generate a new summary
        """
        # Summarize after first 10 messages
        if message_count >= 10 and last_summary_at is None:
            return True
        
        # Re-summarize every 20 messages after that
        if last_summary_at is not None:
            messages_since_summary = message_count - last_summary_at
            if messages_since_summary >= 20:
                return True
        
        return False
    
    def score_conversation_importance(self, summary: str) -> int:
        """
        Score the importance of a conversation from 1-10.
        
        Args:
            summary: Conversation summary
            
        Returns:
            int: Importance score (1-10)
        """
        try:
            if not summary:
                return 5  # Default medium importance
            
            prompt = self.importance_scoring_prompt.format(summary=summary)
            
            response = self.client.chat(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are an expert at assessing conversation importance."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                options={
                    "temperature": 0.1,
                    "num_predict": 10,
                }
            )
            
            # Extract number from response
            score_text = response['message']['content'].strip()
            score = int(''.join(filter(str.isdigit, score_text)) or '5')
            
            # Clamp to 1-10 range
            score = max(1, min(10, score))
            
            logger.info(f"Conversation importance score: {score}")
            return score
            
        except Exception as e:
            logger.error(f"Error scoring conversation importance: {e}")
            return 5  # Default to medium importance on error
    
    def compress_context(
        self, 
        messages: List[Dict[str, str]], 
        max_messages: int = 10
    ) -> Tuple[List[Dict[str, str]], Optional[str]]:
        """
        Compress conversation context by summarizing older messages.
        
        Args:
            messages: Full message history
            max_messages: Maximum recent messages to keep unsummarized
            
        Returns:
            tuple: (recent_messages, summary_of_older_messages)
        """
        if len(messages) <= max_messages:
            return messages, None
        
        # Split into old and recent
        old_messages = messages[:-max_messages]
        recent_messages = messages[-max_messages:]
        
        # Summarize old messages
        summary = self.summarize_conversation(old_messages)
        
        logger.info(f"Compressed {len(old_messages)} old messages into summary")
        
        return recent_messages, summary
    
    def _format_conversation(self, messages: List[Dict[str, str]]) -> str:
        """
        Format messages into readable conversation text.
        
        Args:
            messages: List of message dicts
            
        Returns:
            str: Formatted conversation
        """
        lines = []
        for msg in messages:
            role = msg.get('role', 'unknown').title()
            content = msg.get('content', '')
            lines.append(f"{role}: {content}")
        
        return "\n".join(lines)
    
    def extract_key_points(self, summary: str, max_points: int = 5) -> List[str]:
        """
        Extract key points from a conversation summary.
        
        Args:
            summary: Conversation summary
            max_points: Maximum number of points to extract
            
        Returns:
            list: Key points as separate strings
        """
        try:
            if not summary:
                return []
            
            prompt = f"""Extract the {max_points} most important key points from this conversation summary.
Return them as a numbered list.

Summary:
{summary}

Key Points:"""
            
            response = self.client.chat(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You extract key information clearly and concisely."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                options={
                    "temperature": 0.3,
                    "num_predict": 300,
                }
            )
            
            # Parse numbered list
            points_text = response['message']['content'].strip()
            points = []
            
            for line in points_text.split('\n'):
                line = line.strip()
                # Remove numbering
                if line and (line[0].isdigit() or line.startswith('-') or line.startswith('•')):
                    # Remove leading number/bullet and clean up
                    point = line.lstrip('0123456789.-•) ').strip()
                    if point:
                        points.append(point)
            
            return points[:max_points]
            
        except Exception as e:
            logger.error(f"Error extracting key points: {e}")
            return []
    
    def generate_conversation_title(self, messages: List[Dict[str, str]]) -> str:
        """
        Generate a descriptive title for a conversation based on early messages.
        
        Args:
            messages: First few messages of the conversation
            
        Returns:
            str: Generated title
        """
        try:
            if not messages:
                return "New Conversation"
            
            # Use first 5 messages for title generation
            sample_messages = messages[:5]
            conversation_text = self._format_conversation(sample_messages)
            
            prompt = f"""Generate a short, descriptive title (3-6 words) for this conversation.
The title should capture the main topic or purpose.

Conversation:
{conversation_text}

Title:"""
            
            response = self.client.chat(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You create clear, concise conversation titles."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                options={
                    "temperature": 0.5,
                    "num_predict": 50,
                }
            )
            
            title = response['message']['content'].strip()
            
            # Clean up title (remove quotes, limit length)
            title = title.strip('"\'')
            if len(title) > 60:
                title = title[:57] + "..."
            
            logger.info(f"Generated title: {title}")
            return title
            
        except Exception as e:
            logger.error(f"Error generating title: {e}")
            return "New Conversation"
    
    def analyze_conversation_flow(self, messages: List[Dict[str, str]]) -> Dict:
        """
        Analyze the flow and structure of a conversation.
        
        Args:
            messages: Conversation messages
            
        Returns:
            dict: Analysis including turn count, avg length, etc.
        """
        if not messages:
            return {
                "total_messages": 0,
                "user_messages": 0,
                "assistant_messages": 0,
                "avg_user_length": 0,
                "avg_assistant_length": 0,
                "total_tokens_estimate": 0
            }
        
        user_messages = [m for m in messages if m.get('role') == 'user']
        assistant_messages = [m for m in messages if m.get('role') == 'assistant']
        
        # Calculate average lengths
        avg_user_length = (
            sum(len(m.get('content', '')) for m in user_messages) / len(user_messages)
            if user_messages else 0
        )
        
        avg_assistant_length = (
            sum(len(m.get('content', '')) for m in assistant_messages) / len(assistant_messages)
            if assistant_messages else 0
        )
        
        # Rough token estimate (1 token ≈ 4 characters)
        total_chars = sum(len(m.get('content', '')) for m in messages)
        total_tokens_estimate = total_chars // 4
        
        return {
            "total_messages": len(messages),
            "user_messages": len(user_messages),
            "assistant_messages": len(assistant_messages),
            "avg_user_length": int(avg_user_length),
            "avg_assistant_length": int(avg_assistant_length),
            "total_tokens_estimate": total_tokens_estimate,
            "conversation_depth": len(user_messages)  # Number of user turns
        }


# Global context engine instance
context_engine = ContextEngine()
