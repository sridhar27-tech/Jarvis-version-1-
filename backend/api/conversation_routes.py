"""
Conversation Management API Routes
Create, read, update, and manage conversations
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List, Dict
from datetime import datetime

from database import get_db, crud
from auth import get_current_user
from core.context_engine import context_engine
from core.entity_extractor import entity_extractor

router = APIRouter(prefix="/conversations", tags=["Conversations"])


# ==================== Request/Response Models ====================

class ConversationCreate(BaseModel):
    """Create new conversation"""
    title: Optional[str] = "New Conversation"


class ConversationUpdate(BaseModel):
    """Update conversation"""
    title: Optional[str] = None
    summary: Optional[str] = None
    topics: Optional[List[str]] = None
    entities: Optional[Dict] = None
    is_active: Optional[bool] = None


class MessageCreate(BaseModel):
    """Create new message"""
    role: str
    content: str
    model: Optional[str] = None
    metadata: Optional[Dict] = None


class MessageResponse(BaseModel):
    """Message response"""
    id: str
    conversation_id: str
    role: str
    content: str
    model: Optional[str]
    tokens: Optional[int]
    sentiment: Optional[str]
    created_at: datetime
    
    class Config:
        from_attributes = True


class ConversationResponse(BaseModel):
    """Conversation response"""
    id: str
    user_id: str
    title: str
    summary: Optional[str]
    topics: List[str]
    entities: Dict
    is_active: bool
    message_count: int
    created_at: datetime
    updated_at: Optional[datetime]
    last_message_at: Optional[datetime]
    
    class Config:
        from_attributes = True


class ConversationWithMessages(ConversationResponse):
    """Conversation with messages"""
    messages: List[MessageResponse]


# ==================== Routes ====================

@router.post("/", response_model=ConversationResponse, status_code=status.HTTP_201_CREATED)
async def create_conversation(
    conversation_data: ConversationCreate,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Create a new conversation
    """
    conversation = crud.create_conversation(
        db,
        user_id=current_user.id,
        title=conversation_data.title
    )
    
    return conversation


@router.get("/", response_model=List[ConversationResponse])
async def get_user_conversations(
    active_only: bool = Query(True, description="Return only active conversations"),
    skip: int = Query(0, ge=0, description="Number of conversations to skip"),
    limit: int = Query(50, ge=1, le=100, description="Maximum conversations to return"),
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get all conversations for current user
    """
    conversations = crud.get_user_conversations(
        db,
        user_id=current_user.id,
        active_only=active_only,
        skip=skip,
        limit=limit
    )
    
    return conversations


@router.get("/{conversation_id}", response_model=ConversationWithMessages)
async def get_conversation(
    conversation_id: str,
    include_messages: bool = Query(True, description="Include messages in response"),
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get a specific conversation by ID
    """
    conversation = crud.get_conversation(db, conversation_id)
    
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found"
        )
    
    # Verify ownership
    if conversation.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    # Add messages if requested
    if include_messages:
        messages = crud.get_conversation_messages(db, conversation_id)
        return ConversationWithMessages(
            **conversation.__dict__,
            messages=messages
        )
    
    return conversation


@router.patch("/{conversation_id}", response_model=ConversationResponse)
async def update_conversation(
    conversation_id: str,
    update_data: ConversationUpdate,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Update conversation metadata
    """
    conversation = crud.get_conversation(db, conversation_id)
    
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found"
        )
    
    if conversation.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    updates = {k: v for k, v in update_data.dict().items() if v is not None}
    
    if not updates:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No data to update"
        )
    
    updated_conversation = crud.update_conversation(db, conversation_id, **updates)
    
    return updated_conversation


@router.delete("/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_conversation(
    conversation_id: str,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Delete a conversation (permanent)
    """
    conversation = crud.get_conversation(db, conversation_id)
    
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found"
        )
    
    if conversation.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    crud.delete_conversation(db, conversation_id)
    return None


@router.post("/{conversation_id}/archive", response_model=ConversationResponse)
async def archive_conversation(
    conversation_id: str,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Archive a conversation (soft delete)
    """
    conversation = crud.get_conversation(db, conversation_id)
    
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found"
        )
    
    if conversation.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    archived = crud.archive_conversation(db, conversation_id)
    return archived


@router.post("/{conversation_id}/messages", response_model=MessageResponse, status_code=status.HTTP_201_CREATED)
async def create_message(
    conversation_id: str,
    message_data: MessageCreate,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Add a message to a conversation
    """
    conversation = crud.get_conversation(db, conversation_id)
    
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found"
        )
    
    if conversation.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    message = crud.create_message(
        db,
        conversation_id=conversation_id,
        role=message_data.role,
        content=message_data.content,
        model=message_data.model,
        metadata=message_data.metadata
    )
    
    return message


@router.get("/{conversation_id}/messages", response_model=List[MessageResponse])
async def get_conversation_messages_endpoint(
    conversation_id: str,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get all messages in a conversation
    """
    conversation = crud.get_conversation(db, conversation_id)
    
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found"
        )
    
    if conversation.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    messages = crud.get_conversation_messages(
        db,
        conversation_id,
        skip=skip,
        limit=limit
    )
    
    return messages


@router.get("/{conversation_id}/stats", response_model=dict)
async def get_conversation_stats(
    conversation_id: str,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get conversation statistics
    """
    conversation = crud.get_conversation(db, conversation_id)
    
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found"
        )
    
    if conversation.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    stats = crud.get_conversation_stats(db, conversation_id)
    return stats


@router.post("/{conversation_id}/summarize", response_model=dict)
async def summarize_conversation(
    conversation_id: str,
    force_update: bool = Query(False, description="Force regenerate summary even if exists"),
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Generate or update conversation summary using AI
    """
    conversation = crud.get_conversation(db, conversation_id)
    
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found"
        )
    
    if conversation.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    # Check if summary already exists
    if conversation.summary and not force_update:
        return {
            "summary": conversation.summary,
            "generated": False,
            "message": "Using existing summary. Use force_update=true to regenerate."
        }
    
    # Get all messages
    messages = crud.get_conversation_messages(db, conversation_id)
    
    if not messages:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot summarize empty conversation"
        )
    
    # Format messages for context engine
    message_list = [
        {"role": msg.role, "content": msg.content}
        for msg in messages
    ]
    
    # Generate summary
    summary = context_engine.summarize_conversation(
        message_list,
        previous_summary=conversation.summary if force_update else None
    )
    
    # Update conversation with summary
    crud.update_conversation(db, conversation_id, summary=summary)
    
    # Also generate title if this is a new conversation
    if conversation.title == "New Conversation" and len(messages) >= 3:
        title = context_engine.generate_conversation_title(message_list)
        crud.update_conversation(db, conversation_id, title=title)
    
    return {
        "summary": summary,
        "generated": True,
        "message_count": len(messages),
        "importance_score": context_engine.score_conversation_importance(summary)
    }


@router.get("/{conversation_id}/key-points", response_model=dict)
async def get_conversation_key_points(
    conversation_id: str,
    max_points: int = Query(5, ge=1, le=10, description="Maximum key points to extract"),
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Extract key points from conversation summary
    """
    conversation = crud.get_conversation(db, conversation_id)
    
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found"
        )
    
    if conversation.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    # Ensure conversation has summary
    if not conversation.summary:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Conversation must be summarized first. Use POST /conversations/{id}/summarize"
        )
    
    # Extract key points
    key_points = context_engine.extract_key_points(conversation.summary, max_points=max_points)
    
    return {
        "conversation_id": conversation_id,
        "summary": conversation.summary,
        "key_points": key_points,
        "count": len(key_points)
    }


@router.get("/{conversation_id}/analysis", response_model=dict)
async def analyze_conversation(
    conversation_id: str,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Analyze conversation flow and provide insights
    """
    conversation = crud.get_conversation(db, conversation_id)
    
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found"
        )
    
    if conversation.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    # Get messages for analysis
    messages = crud.get_conversation_messages(db, conversation_id)
    
    if not messages:
        return {
            "conversation_id": conversation_id,
            "analysis": "No messages to analyze",
            "metrics": {}
        }
    
    # Format messages
    message_list = [
        {"role": msg.role, "content": msg.content}
        for msg in messages
    ]
    
    # Analyze conversation flow
    analysis = context_engine.analyze_conversation_flow(message_list)
    
    return {
        "conversation_id": conversation_id,
        "title": conversation.title,
        "summary": conversation.summary,
        "metrics": analysis,
        "created_at": conversation.created_at,
        "last_message_at": conversation.last_message_at
    }


@router.post("/{conversation_id}/extract-entities", response_model=dict)
async def extract_conversation_entities(
    conversation_id: str,
    update_conversation: bool = Query(True, description="Update conversation with extracted entities"),
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Extract entities and topics from conversation
    """
    conversation = crud.get_conversation(db, conversation_id)
    
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found"
        )
    
    if conversation.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    # Get messages
    messages = crud.get_conversation_messages(db, conversation_id)
    
    if not messages:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot extract entities from empty conversation"
        )
    
    # Format messages
    message_list = [
        {
            "role": msg.role, 
            "content": msg.content,
            "timestamp": msg.created_at.isoformat()
        }
        for msg in messages
    ]
    
    # Extract entities and topics
    entity_data = entity_extractor.track_conversation_entities(message_list)
    
    # Update conversation if requested
    if update_conversation:
        # Convert entities to simpler format for database
        db_entities = {}
        for category, items in entity_data.get("entities", {}).items():
            db_entities[category] = list(items.keys())
        
        crud.update_conversation(
            db,
            conversation_id,
            entities=db_entities,
            topics=entity_data.get("topics", [])
        )
    
    return {
        "conversation_id": conversation_id,
        "entities": entity_data.get("entities", {}),
        "topics": entity_data.get("topics", []),
        "entity_count": entity_data.get("entity_count", 0),
        "topic_count": entity_data.get("topic_count", 0),
        "updated": update_conversation
    }


@router.post("/{conversation_id}/track-topics", response_model=dict)
async def track_conversation_topics(
    conversation_id: str,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Track and analyze conversation topics over time
    """
    conversation = crud.get_conversation(db, conversation_id)
    
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found"
        )
    
    if conversation.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    # Get messages
    messages = crud.get_conversation_messages(db, conversation_id)
    
    if not messages:
        return {
            "conversation_id": conversation_id,
            "topics": [],
            "message": "No messages to analyze"
        }
    
    # Group messages by time segments for topic evolution
    # Extract topics from early, middle, and late conversation
    total = len(messages)
    
    segments = {
        "early": messages[:max(5, total // 3)],
        "middle": messages[max(5, total // 3):2 * total // 3] if total > 10 else [],
        "late": messages[2 * total // 3:] if total > 10 else []
    }
    
    topic_evolution = {}
    
    for segment_name, segment_messages in segments.items():
        if segment_messages:
            # Combine user messages for topic extraction
            text = " ".join([
                msg.content for msg in segment_messages 
                if msg.role == "user"
            ])
            
            if text:
                topics = entity_extractor.extract_topics(text)
                topic_evolution[segment_name] = topics
    
    # Update conversation topics with latest
    if topic_evolution.get("late") or topic_evolution.get("middle"):
        latest_topics = topic_evolution.get("late") or topic_evolution.get("middle")
        crud.update_conversation(db, conversation_id, topics=latest_topics)
    
    return {
        "conversation_id": conversation_id,
        "topic_evolution": topic_evolution,
        "current_topics": conversation.topics,
        "message": "Topics tracked across conversation timeline"
    }
