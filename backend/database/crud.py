"""
CRUD Operations for JARVIS v2.0 Database Models

Provides Create, Read, Update, Delete operations for:
- Users
- Conversations
- Messages  
- UserSettings
"""

from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, desc
from typing import List, Optional, Dict, Any
from datetime import datetime
from . import models
import uuid


# ==================== USER CRUD ====================

def create_user(
    db: Session,
    username: str,
    email: str,
    password_hash: str,
    full_name: Optional[str] = None
) -> models.User:
    """Create a new user"""
    user = models.User(
        id=str(uuid.uuid4()),
        username=username,
        email=email,
        password_hash=password_hash,
        full_name=full_name,
        is_active=True,
        is_verified=False
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    
    # Create default settings for user
    create_user_settings(db, user.id)
    
    return user


def get_user(db: Session, user_id: str) -> Optional[models.User]:
    """Get user by ID"""
    return db.query(models.User).filter(models.User.id == user_id).first()


def get_user_by_username(db: Session, username: str) -> Optional[models.User]:
    """Get user by username"""
    return db.query(models.User).filter(models.User.username == username).first()


def get_user_by_email(db: Session, email: str) -> Optional[models.User]:
    """Get user by email"""
    return db.query(models.User).filter(models.User.email == email).first()


def get_user_by_api_key(db: Session, api_key: str) -> Optional[models.User]:
    """Get user by API key"""
    return db.query(models.User).filter(models.User.api_key == api_key).first()


def get_users(db: Session, skip: int = 0, limit: int = 100) -> List[models.User]:
    """Get all users with pagination"""
    return db.query(models.User).offset(skip).limit(limit).all()


def update_user(
    db: Session,
    user_id: str,
    **kwargs
) -> Optional[models.User]:
    """Update user fields"""
    user = get_user(db, user_id)
    if not user:
        return None
    
    for key, value in kwargs.items():
        if hasattr(user, key):
            setattr(user, key, value)
    
    user.updated_at = datetime.now()
    db.commit()
    db.refresh(user)
    return user


def update_user_last_login(db: Session, user_id: str) -> Optional[models.User]:
    """Update user's last login timestamp"""
    return update_user(db, user_id, last_login=datetime.now())


def delete_user(db: Session, user_id: str) -> bool:
    """Delete user (cascades to conversations, messages, settings)"""
    user = get_user(db, user_id)
    if not user:
        return False
    
    db.delete(user)
    db.commit()
    return True


def generate_api_key(db: Session, user_id: str) -> Optional[str]:
    """Generate and assign API key to user"""
    api_key = f"jarvis_{uuid.uuid4().hex}"
    user = update_user(db, user_id, api_key=api_key)
    return user.api_key if user else None


# ==================== CONVERSATION CRUD ====================

def create_conversation(
    db: Session,
    user_id: str,
    title: str = "New Conversation"
) -> models.Conversation:
    """Create a new conversation"""
    conversation = models.Conversation(
        id=str(uuid.uuid4()),
        user_id=user_id,
        title=title,
        is_active=True,
        message_count=0,
        topics=[],
        entities={}
    )
    db.add(conversation)
    db.commit()
    db.refresh(conversation)
    return conversation


def get_conversation(db: Session, conversation_id: str) -> Optional[models.Conversation]:
    """Get conversation by ID"""
    return db.query(models.Conversation).filter(
        models.Conversation.id == conversation_id
    ).first()


def get_user_conversations(
    db: Session,
    user_id: str,
    active_only: bool = True,
    skip: int = 0,
    limit: int = 50
) -> List[models.Conversation]:
    """Get all conversations for a user"""
    query = db.query(models.Conversation).filter(models.Conversation.user_id == user_id)
    
    if active_only:
        query = query.filter(models.Conversation.is_active == True)
    
    return query.order_by(desc(models.Conversation.updated_at)).offset(skip).limit(limit).all()


def update_conversation(
    db: Session,
    conversation_id: str,
    **kwargs
) -> Optional[models.Conversation]:
    """Update conversation fields"""
    conversation = get_conversation(db, conversation_id)
    if not conversation:
        return None
    
    for key, value in kwargs.items():
        if hasattr(conversation, key):
            setattr(conversation, key, value)
    
    conversation.updated_at = datetime.now()
    db.commit()
    db.refresh(conversation)
    return conversation


def update_conversation_metadata(
    db: Session,
    conversation_id: str,
    topics: Optional[List[str]] = None,
    entities: Optional[Dict] = None,
    summary: Optional[str] = None
) -> Optional[models.Conversation]:
    """Update conversation context metadata"""
    updates = {}
    if topics is not None:
        updates['topics'] = topics
    if entities is not None:
        updates['entities'] = entities
    if summary is not None:
        updates['summary'] = summary
    
    return update_conversation(db, conversation_id, **updates)


def increment_message_count(
    db: Session,
    conversation_id: str
) -> Optional[models.Conversation]:
    """Increment message count and update last_message_at"""
    conversation = get_conversation(db, conversation_id)
    if not conversation:
        return None
    
    conversation.message_count += 1
    conversation.last_message_at = datetime.now()
    conversation.updated_at = datetime.now()
    db.commit()
    db.refresh(conversation)
    return conversation


def delete_conversation(db: Session, conversation_id: str) -> bool:
    """Delete conversation (cascades to messages)"""
    conversation = get_conversation(db, conversation_id)
    if not conversation:
        return False
    
    db.delete(conversation)
    db.commit()
    return True


def archive_conversation(db: Session, conversation_id: str) -> Optional[models.Conversation]:
    """Archive conversation (set is_active to False)"""
    return update_conversation(db, conversation_id, is_active=False)


# ==================== MESSAGE CRUD ====================

def create_message(
    db: Session,
    conversation_id: str,
    role: str,
    content: str,
    model: Optional[str] = None,
    tokens: Optional[int] = None,
    metadata: Optional[Dict] = None
) -> models.Message:
    """Create a new message"""
    message = models.Message(
        id=str(uuid.uuid4()),
        conversation_id=conversation_id,
        role=role,
        content=content,
        model=model,
        tokens=tokens,
        message_metadata=metadata or {},
        is_edited=False,
        is_deleted=False
    )
    db.add(message)
    
    # Update conversation message count
    increment_message_count(db, conversation_id)
    
    db.commit()
    db.refresh(message)
    return message


def get_message(db: Session, message_id: str) -> Optional[models.Message]:
    """Get message by ID"""
    return db.query(models.Message).filter(models.Message.id == message_id).first()


def get_conversation_messages(
    db: Session,
    conversation_id: str,
    include_deleted: bool = False,
    skip: int = 0,
    limit: int = 100
) -> List[models.Message]:
    """Get all messages in a conversation"""
    query = db.query(models.Message).filter(
        models.Message.conversation_id == conversation_id
    )
    
    if not include_deleted:
        query = query.filter(models.Message.is_deleted == False)
    
    return query.order_by(models.Message.created_at).offset(skip).limit(limit).all()


def get_recent_messages(
    db: Session,
    conversation_id: str,
    limit: int = 10
) -> List[models.Message]:
    """Get most recent messages from a conversation"""
    return db.query(models.Message).filter(
        and_(
            models.Message.conversation_id == conversation_id,
            models.Message.is_deleted == False
        )
    ).order_by(desc(models.Message.created_at)).limit(limit).all()


def update_message(
    db: Session,
    message_id: str,
    **kwargs
) -> Optional[models.Message]:
    """Update message fields"""
    message = get_message(db, message_id)
    if not message:
        return None
    
    # Mark as edited if content is being changed
    if 'content' in kwargs and kwargs['content'] != message.content:
        message.is_edited = True
    
    for key, value in kwargs.items():
        if hasattr(message, key):
            setattr(message, key, value)
    
    message.updated_at = datetime.now()
    db.commit()
    db.refresh(message)
    return message


def delete_message(db: Session, message_id: str, soft_delete: bool = True) -> bool:
    """Delete message (soft or hard delete)"""
    message = get_message(db, message_id)
    if not message:
        return False
    
    if soft_delete:
        message.is_deleted = True
        message.updated_at = datetime.now()
        db.commit()
    else:
        db.delete(message)
        db.commit()
    
    return True


def search_messages(
    db: Session,
    user_id: str,
    query: str,
    limit: int = 50
) -> List[models.Message]:
    """Search messages by content across user's conversations"""
    return db.query(models.Message).join(models.Conversation).filter(
        and_(
            models.Conversation.user_id == user_id,
            models.Message.content.contains(query),
            models.Message.is_deleted == False
        )
    ).order_by(desc(models.Message.created_at)).limit(limit).all()


# ==================== USER SETTINGS CRUD ====================

def create_user_settings(
    db: Session,
    user_id: str,
    **kwargs
) -> models.UserSettings:
    """Create user settings with defaults"""
    settings = models.UserSettings(
        id=str(uuid.uuid4()),
        user_id=user_id,
        preferred_model=kwargs.get('preferred_model', 'llama3'),
        personality_mode=kwargs.get('personality_mode', 'professional'),
        response_length=kwargs.get('response_length', 'medium'),
        voice_enabled=kwargs.get('voice_enabled', True),
        voice_language=kwargs.get('voice_language', 'en'),
        voice_speed=kwargs.get('voice_speed', 150),
        voice_gender=kwargs.get('voice_gender', 'male'),
        wake_word=kwargs.get('wake_word', 'hey jarvis'),
        theme=kwargs.get('theme', 'dark'),
        notifications_enabled=kwargs.get('notifications_enabled', True),
        sound_effects=kwargs.get('sound_effects', True),
        integrations=kwargs.get('integrations', {}),
        store_conversations=kwargs.get('store_conversations', True),
        analytics_enabled=kwargs.get('analytics_enabled', True)
    )
    db.add(settings)
    db.commit()
    db.refresh(settings)
    return settings


def get_user_settings(db: Session, user_id: str) -> Optional[models.UserSettings]:
    """Get user settings"""
    return db.query(models.UserSettings).filter(
        models.UserSettings.user_id == user_id
    ).first()


def update_user_settings(
    db: Session,
    user_id: str,
    **kwargs
) -> Optional[models.UserSettings]:
    """Update user settings"""
    settings = get_user_settings(db, user_id)
    if not settings:
        return None
    
    for key, value in kwargs.items():
        if hasattr(settings, key):
            setattr(settings, key, value)
    
    settings.updated_at = datetime.now()
    db.commit()
    db.refresh(settings)
    return settings


def update_integration_settings(
    db: Session,
    user_id: str,
    service: str,
    config: Dict[str, Any]
) -> Optional[models.UserSettings]:
    """Update integration settings for a specific service"""
    settings = get_user_settings(db, user_id)
    if not settings:
        return None
    
    integrations = settings.integrations or {}
    integrations[service] = config
    
    return update_user_settings(db, user_id, integrations=integrations)


def get_integration_config(
    db: Session,
    user_id: str,
    service: str
) -> Optional[Dict[str, Any]]:
    """Get integration configuration for a specific service"""
    settings = get_user_settings(db, user_id)
    if not settings or not settings.integrations:
        return None
    
    return settings.integrations.get(service)


# ==================== STATISTICS & ANALYTICS ====================

def get_user_stats(db: Session, user_id: str) -> Dict[str, Any]:
    """Get statistics for a user"""
    user = get_user(db, user_id)
    if not user:
        return {}
    
    total_conversations = db.query(models.Conversation).filter(
        models.Conversation.user_id == user_id
    ).count()
    
    active_conversations = db.query(models.Conversation).filter(
        and_(
            models.Conversation.user_id == user_id,
            models.Conversation.is_active == True
        )
    ).count()
    
    total_messages = db.query(models.Message).join(models.Conversation).filter(
        models.Conversation.user_id == user_id
    ).count()
    
    return {
        "user_id": user_id,
        "username": user.username,
        "total_conversations": total_conversations,
        "active_conversations": active_conversations,
        "total_messages": total_messages,
        "created_at": user.created_at,
        "last_login": user.last_login
    }


def get_conversation_stats(db: Session, conversation_id: str) -> Dict[str, Any]:
    """Get statistics for a conversation"""
    conversation = get_conversation(db, conversation_id)
    if not conversation:
        return {}
    
    messages = get_conversation_messages(db, conversation_id, include_deleted=False)
    
    user_messages = sum(1 for m in messages if m.role == "user")
    assistant_messages = sum(1 for m in messages if m.role == "assistant")
    total_tokens = sum(m.tokens for m in messages if m.tokens)
    
    return {
        "conversation_id": conversation_id,
        "title": conversation.title,
        "user_messages": user_messages,
        "assistant_messages": assistant_messages,
        "total_messages": len(messages),
        "total_tokens": total_tokens,
        "created_at": conversation.created_at,
        "last_message_at": conversation.last_message_at,
        "topics": conversation.topics,
        "is_active": conversation.is_active
    }
