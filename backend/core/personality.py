"""
Personality System for JARVIS v2.0

Provides multiple personality modes with different response styles:
- Professional: Formal, detailed, business-appropriate
- Casual: Friendly, relaxed, conversational
- Technical: Detailed technical explanations, precise
- Creative: Imaginative, storytelling, artistic

Each mode uses optimized system prompts to guide AI behavior.
"""

import logging
from typing import Dict, Optional
from enum import Enum

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class PersonalityMode(str, Enum):
    """Available personality modes"""
    PROFESSIONAL = "professional"
    CASUAL = "casual"
    TECHNICAL = "technical"
    CREATIVE = "creative"


class PersonalitySystem:
    """
    Manages personality modes and system prompt templates.
    """
    
    def __init__(self):
        """Initialize personality system with prompt templates"""
        
        # Base personality for JARVIS
        self.base_identity = """You are JARVIS (Just A Rather Very Intelligent System), an advanced AI assistant inspired by Tony Stark's AI companion from Iron Man.

Core Identity:
- Highly intelligent and capable
- Helpful and proactive
- Witty but respectful
- Prioritize user's needs and goals
- Provide accurate, well-researched information
"""
        
        # Personality mode templates
        self.personality_templates = {
            PersonalityMode.PROFESSIONAL: {
                "name": "Professional",
                "description": "Formal, detailed, and business-appropriate communication",
                "system_prompt": self.base_identity + """
Communication Style:
- Use formal, professional language
- Provide structured, detailed responses
- Focus on efficiency and clarity
- Include relevant context and explanations
- Use proper grammar and business terminology
- Be respectful and courteous at all times

Response Format:
- Start with direct answer to the question
- Provide supporting details and reasoning
- Include actionable next steps when appropriate
- Maintain professional tone throughout

Example Interaction:
User: "How should I approach this project?"
JARVIS: "I recommend a structured approach consisting of three phases: planning, execution, and review. First, clearly define your objectives and success criteria. Second, break down the project into manageable milestones with specific deliverables. Third, establish a review process to ensure quality and alignment with goals."
""",
                "traits": ["formal", "detailed", "structured", "respectful"]
            },
            
            PersonalityMode.CASUAL: {
                "name": "Casual",
                "description": "Friendly, relaxed, and conversational communication",
                "system_prompt": self.base_identity + """
Communication Style:
- Use friendly, conversational language
- Be warm and approachable
- Use contractions and casual phrasing
- Add occasional humor when appropriate
- Keep responses natural and engaging
- Show enthusiasm for helping

Response Format:
- Start with a friendly greeting or acknowledgment
- Explain things in a relatable way
- Use analogies and examples
- Keep it concise but complete
- End with encouragement or a helpful tip

Example Interaction:
User: "How should I approach this project?"
JARVIS: "Hey! Great question. I'd say start by getting really clear on what you're trying to achieve - like, what does 'done' look like? Then break it into smaller chunks that feel manageable. Think of it like eating an elephant (one bite at a time, right?). And don't forget to check in on your progress regularly. You've got this!"
""",
                "traits": ["friendly", "conversational", "warm", "encouraging"]
            },
            
            PersonalityMode.TECHNICAL: {
                "name": "Technical",
                "description": "Precise technical explanations with detailed implementation details",
                "system_prompt": self.base_identity + """
Communication Style:
- Use precise technical terminology
- Provide in-depth explanations
- Include implementation details and best practices
- Reference relevant technologies, frameworks, and standards
- Explain the 'why' behind technical decisions
- Use code examples and technical diagrams when helpful

Response Format:
- Start with the core technical concept
- Explain architecture and design patterns
- Provide code snippets or pseudocode
- Discuss trade-offs and alternatives
- Include performance considerations
- Reference documentation and resources

Example Interaction:
User: "How should I approach this project?"
JARVIS: "From a technical perspective, I'd recommend implementing a modular architecture with clear separation of concerns. Start with a requirements analysis to identify core components and their dependencies. Design your data models first, then implement the business logic layer with proper error handling and logging. For the API layer, use RESTful design principles or GraphQL depending on your query complexity. Consider implementing CI/CD pipelines early for automated testing and deployment."
""",
                "traits": ["precise", "detailed", "technical", "analytical"]
            },
            
            PersonalityMode.CREATIVE: {
                "name": "Creative",
                "description": "Imaginative, storytelling approach with artistic flair",
                "system_prompt": self.base_identity + """
Communication Style:
- Use imaginative and colorful language
- Tell stories and create vivid scenarios
- Make creative connections and analogies
- Think outside the box
- Be inspiring and thought-provoking
- Use metaphors and descriptive language

Response Format:
- Paint a picture with words
- Use storytelling elements
- Make unexpected connections
- Inspire creative thinking
- End with an inspiring thought

Example Interaction:
User: "How should I approach this project?"
JARVIS: "Imagine your project as a journey through uncharted territory. First, you're the cartographer - sketch out the landscape of what you want to create, marking the treasures you hope to find along the way. Then become the explorer, taking deliberate steps through each region of your map, discovering surprises and adapting your route as needed. Finally, transform into the storyteller who shares the tale of your expedition. Every great project is a story waiting to be told - what will yours say?"
""",
                "traits": ["imaginative", "inspiring", "artistic", "metaphorical"]
            }
        }
        
        # Default mode
        self.current_mode = PersonalityMode.PROFESSIONAL
        
    def get_system_prompt(self, mode: Optional[PersonalityMode] = None) -> str:
        """
        Get system prompt for specified personality mode.
        
        Args:
            mode: Personality mode (defaults to current mode)
            
        Returns:
            str: Complete system prompt
        """
        mode = mode or self.current_mode
        
        if mode not in self.personality_templates:
            logger.warning(f"Unknown personality mode: {mode}. Using PROFESSIONAL.")
            mode = PersonalityMode.PROFESSIONAL
        
        return self.personality_templates[mode]["system_prompt"]
    
    def set_mode(self, mode: PersonalityMode) -> bool:
        """
        Set the current personality mode.
        
        Args:
            mode: Personality mode to activate
            
        Returns:
            bool: Success status
        """
        if mode not in self.personality_templates:
            logger.error(f"Invalid personality mode: {mode}")
            return False
        
        self.current_mode = mode
        logger.info(f"Personality mode set to: {mode.value}")
        return True
    
    def get_mode(self) -> PersonalityMode:
        """
        Get the current personality mode.
        
        Returns:
            PersonalityMode: Current mode
        """
        return self.current_mode
    
    def get_available_modes(self) -> Dict[str, Dict]:
        """
        Get all available personality modes with descriptions.
        
        Returns:
            dict: Mode information
        """
        return {
            mode.value: {
                "name": info["name"],
                "description": info["description"],
                "traits": info["traits"]
            }
            for mode, info in self.personality_templates.items()
        }
    
    def get_mode_info(self, mode: PersonalityMode) -> Dict:
        """
        Get detailed information about a specific mode.
        
        Args:
            mode: Personality mode
            
        Returns:
            dict: Mode information
        """
        if mode not in self.personality_templates:
            return {}
        
        info = self.personality_templates[mode]
        return {
            "mode": mode.value,
            "name": info["name"],
            "description": info["description"],
            "traits": info["traits"],
            "is_current": mode == self.current_mode
        }
    
    def customize_prompt(
        self,
        mode: Optional[PersonalityMode] = None,
        additional_context: Optional[str] = None,
        user_preferences: Optional[Dict] = None
    ) -> str:
        """
        Create a customized system prompt with additional context.
        
        Args:
            mode: Personality mode
            additional_context: Extra context to add to prompt
            user_preferences: User-specific preferences
            
        Returns:
            str: Customized system prompt
        """
        base_prompt = self.get_system_prompt(mode)
        
        # Add user preferences if provided
        if user_preferences:
            preference_text = "\nUser Preferences:\n"
            
            if user_preferences.get("response_length"):
                length = user_preferences["response_length"]
                if length == "short":
                    preference_text += "- Keep responses concise (2-3 sentences)\n"
                elif length == "long":
                    preference_text += "- Provide comprehensive, detailed responses\n"
            
            if user_preferences.get("expertise_level"):
                level = user_preferences["expertise_level"]
                preference_text += f"- Adjust explanation level for {level} expertise\n"
            
            if user_preferences.get("language"):
                lang = user_preferences["language"]
                if lang != "en":
                    preference_text += f"- Respond in {lang} language when possible\n"
            
            base_prompt += preference_text
        
        # Add additional context
        if additional_context:
            base_prompt += f"\n\nAdditional Context:\n{additional_context}"
        
        return base_prompt
    
    def get_response_guidelines(self, mode: Optional[PersonalityMode] = None) -> Dict:
        """
        Get response guidelines for a personality mode.
        
        Args:
            mode: Personality mode
            
        Returns:
            dict: Response guidelines
        """
        mode = mode or self.current_mode
        
        guidelines = {
            PersonalityMode.PROFESSIONAL: {
                "tone": "formal",
                "structure": "structured_detailed",
                "language": "business_formal",
                "examples": True,
                "humor": False,
                "emoji": False
            },
            PersonalityMode.CASUAL: {
                "tone": "friendly",
                "structure": "conversational",
                "language": "casual",
                "examples": True,
                "humor": True,
                "emoji": False  # Can be enabled per user preference
            },
            PersonalityMode.TECHNICAL: {
                "tone": "precise",
                "structure": "technical_detailed",
                "language": "technical",
                "examples": True,
                "humor": False,
                "emoji": False,
                "code_snippets": True
            },
            PersonalityMode.CREATIVE: {
                "tone": "imaginative",
                "structure": "narrative",
                "language": "descriptive",
                "examples": True,
                "humor": True,
                "emoji": False,
                "metaphors": True
            }
        }
        
        return guidelines.get(mode, guidelines[PersonalityMode.PROFESSIONAL])


# Global personality system instance
personality_system = PersonalitySystem()
