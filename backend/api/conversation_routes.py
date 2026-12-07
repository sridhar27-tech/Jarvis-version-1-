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
