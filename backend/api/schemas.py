"""
JARVIS API Schemas
Pydantic models for request/response validation.
"""

from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime

# Request Schemas

class ChatRequest(BaseModel):
    """Request model for chat endpoint"""
    message: str = Field(..., min_length=1, max_length=5000, description="User message")
    conversation_id: Optional[str] = Field(None, description="Optional conversation ID")
    
    class Config:
        json_schema_extra = {
            "example": {
                "message": "What time is it?",
                "conversation_id": "user-123"
            }
        }

class VoiceRequest(BaseModel):
    """Request model for voice endpoint"""
    audio_data: Optional[str] = Field(None, description="Base64 encoded audio data")
    use_microphone: bool = Field(True, description="Use system microphone for input")
    speak_response: bool = Field(True, description="Speak the response using TTS")
    
    class Config:
        json_schema_extra = {
            "example": {
                "use_microphone": True,
                "speak_response": True
            }
        }

# Response Schemas

class Message(BaseModel):
    """Individual message model"""
    role: str = Field(..., description="Message role: user or assistant")
    content: str = Field(..., description="Message content")
    timestamp: str = Field(..., description="ISO format timestamp")
    
    class Config:
        json_schema_extra = {
            "example": {
                "role": "assistant",
                "content": "Hello! How may I assist you?",
                "timestamp": "2024-01-01T12:00:00"
            }
        }

class ChatResponse(BaseModel):
    """Response model for chat endpoint"""
    response: str = Field(..., description="JARVIS response")
    conversation_id: str = Field(..., description="Conversation identifier")
    model_used: str = Field(..., description="AI model used")
    timestamp: str = Field(..., description="Response timestamp")
    success: bool = Field(True, description="Request success status")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Additional response metadata")
    
    class Config:
        json_schema_extra = {
            "example": {
                "response": "The current time is 3:30 PM.",
                "conversation_id": "user-123",
                "model_used": "llama3",
                "timestamp": "2024-01-01T15:30:00",
                "success": True,
                "metadata": {}
            }
        }

class VoiceResponse(BaseModel):
    """Response model for voice endpoint"""
    transcribed_text: str = Field(..., description="Transcribed user speech")
    response: str = Field(..., description="JARVIS response")
    audio_played: bool = Field(..., description="Whether audio was played")
    success: bool = Field(True, description="Request success status")
    
    class Config:
        json_schema_extra = {
            "example": {
                "transcribed_text": "What time is it?",
                "response": "The current time is 3:30 PM.",
                "audio_played": True,
                "success": True
            }
        }

class StatusResponse(BaseModel):
    """Response model for status endpoint"""
    status: str = Field(..., description="System status")
    version: str = Field(..., description="JARVIS version")
    ollama_connected: bool = Field(..., description="Ollama connection status")
    model_available: str = Field(..., description="Available AI model")
    memory_size: int = Field(..., description="Number of stored messages")
    uptime: str = Field(..., description="System uptime")
    
    class Config:
        json_schema_extra = {
            "example": {
                "status": "online",
                "version": "1.0.0",
                "ollama_connected": True,
                "model_available": "llama3",
                "memory_size": 42,
                "uptime": "2 hours"
            }
        }

class HistoryResponse(BaseModel):
    """Response model for history endpoint"""
    messages: List[Message] = Field(..., description="Conversation history")
    total_messages: int = Field(..., description="Total message count")
    
    class Config:
        json_schema_extra = {
            "example": {
                "messages": [
                    {
                        "role": "user",
                        "content": "Hello",
                        "timestamp": "2024-01-01T12:00:00"
                    }
                ],
                "total_messages": 1
            }
        }

class ErrorResponse(BaseModel):
    """Response model for errors"""
    success: bool = Field(False, description="Request success status")
    error: str = Field(..., description="Error message")
    details: Optional[Dict[str, Any]] = Field(None, description="Additional error details")
    
    class Config:
        json_schema_extra = {
            "example": {
                "success": False,
                "error": "Ollama connection failed",
                "details": {"host": "localhost:11434"}
            }
        }

class ClearResponse(BaseModel):
    """Response model for clear history endpoint"""
    success: bool = Field(True, description="Operation success status")
    message: str = Field(..., description="Operation result message")
    cleared_count: int = Field(..., description="Number of messages cleared")
    
    class Config:
        json_schema_extra = {
            "example": {
                "success": True,
                "message": "Conversation history cleared",
                "cleared_count": 42
            }
        }
