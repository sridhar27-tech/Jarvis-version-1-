"""
SQLAlchemy ORM Models for JARVIS v2.0

Models:
- User: User accounts with authentication
- Conversation: Conversation sessions
- Message: Individual messages in conversations
- UserSettings: User preferences and configuration
"""

from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, ForeignKey, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from .database import Base
import uuid

def generate_uuid():
    """Generate UUID for primary keys"""
    return str(uuid.uuid4())

class User(Base):
    """User model for authentication and user management"""
    __tablename__ = "users"
    
    id = Column(String(36), primary_key=True, default=generate_uuid)
    username = Column(String(50), unique=True, nullable=False, index=True)
    email = Column(String(100), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    full_name = Column(String(100))
    
    # Authentication
    is_active = Column(Boolean, default=True)
    is_verified = Column(Boolean, default=False)
    api_key = Column(String(100), unique=True, index=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    last_login = Column(DateTime(timezone=True))
    
    # Relationships
    conversations = relationship("Conversation", back_populates="user", cascade="all, delete-orphan")
    settings = relationship("UserSettings", back_populates="user", uselist=False, cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<User(id={self.id}, username={self.username}, email={self.email})>"

class Conversation(Base):
    """Conversation model for chat sessions"""
    __tablename__ = "conversations"
    
    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    
    # Conversation metadata
    title = Column(String(200), default="New Conversation")
    summary = Column(Text)  # AI-generated summary
    
    # Context tracking
    topics = Column(JSON, default=list)  # List of discussed topics
    entities = Column(JSON, default=dict)  # Extracted entities (names, places, dates)
    context_metadata = Column(JSON, default=dict)  # Additional metadata
    
    # Status
    is_active = Column(Boolean, default=True)
    message_count = Column(Integer, default=0)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    last_message_at = Column(DateTime(timezone=True))
    
    # Relationships
    user = relationship("User", back_populates="conversations")
    messages = relationship("Message", back_populates="conversation", cascade="all, delete-orphan", order_by="Message.created_at")
    
    def __repr__(self):
        return f"<Conversation(id={self.id}, title={self.title}, messages={self.message_count})>"

class Message(Base):
    """Message model for individual chat messages"""
    __tablename__ = "messages"
    
    id = Column(String(36), primary_key=True, default=generate_uuid)
    conversation_id = Column(String(36), ForeignKey("conversations.id"), nullable=False, index=True)
    
    # Message content
    role = Column(String(20), nullable=False)  # user, assistant, system
    content = Column(Text, nullable=False)
    
    # Message metadata
    model = Column(String(50))  # AI model used for assistant messages
    tokens = Column(Integer)  # Token count
    message_metadata = Column(JSON, default=dict)  # Additional metadata (voice, skill used, etc.)
    
    # Sentiment analysis (for future emotion detection)
    sentiment = Column(String(20))  # positive, negative, neutral
    sentiment_score = Column(Integer)  # -100 to 100
    
    # Status
    is_edited = Column(Boolean, default=False)
    is_deleted = Column(Boolean, default=False)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    conversation = relationship("Conversation", back_populates="messages")
    
    def __repr__(self):
        content_preview = self.content[:50] + "..." if len(self.content) > 50 else self.content
        return f"<Message(id={self.id}, role={self.role}, content={content_preview})>"

class UserSettings(Base):
    """User settings and preferences"""
    __tablename__ = "user_settings"
    
    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False, unique=True, index=True)
    
    # AI Settings
    preferred_model = Column(String(50), default="llama3")
    personality_mode = Column(String(20), default="professional")  # professional, casual, technical, creative
    response_length = Column(String(20), default="medium")  # short, medium, long
    
    # Voice Settings
    voice_enabled = Column(Boolean, default=True)
    voice_language = Column(String(10), default="en")  # en, es, fr, de, hi
    voice_speed = Column(Integer, default=150)  # WPM
    voice_gender = Column(String(10), default="male")  # male, female
    wake_word = Column(String(50), default="hey jarvis")
    
    # UI Settings
    theme = Column(String(20), default="dark")  # dark, light, cyberpunk, minimal
    notifications_enabled = Column(Boolean, default=True)
    sound_effects = Column(Boolean, default=True)
    
    # Integration Settings (API keys stored encrypted)
    integrations = Column(JSON, default=dict)  # {service: {enabled, config}}
    
    # Privacy Settings
    store_conversations = Column(Boolean, default=True)
    analytics_enabled = Column(Boolean, default=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    user = relationship("User", back_populates="settings")
    
    def __repr__(self):
        return f"<UserSettings(user_id={self.user_id}, model={self.preferred_model}, theme={self.theme})>"
