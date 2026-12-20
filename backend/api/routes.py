"""
JARVIS API Routes
Defines all REST API endpoints.
"""

from fastapi import APIRouter, HTTPException, BackgroundTasks
from api.schemas import (
    ChatRequest, ChatResponse, VoiceRequest, VoiceResponse,
    StatusResponse, HistoryResponse, ErrorResponse, ClearResponse, Message
)
from core.brain import brain
from core.memory import memory
from core.voice import voice_engine
from core.skills import get_skill_for_query
from datetime import datetime
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

router = APIRouter()

# Track server start time
import time
SERVER_START_TIME = time.time()

@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    Handle text-based chat interactions.
    
    Args:
        request: Chat request with message
        
    Returns:
        ChatResponse: AI response
    """
    try:
        logger.info(f"Chat request: {request.message}")
        
        # Add user message to memory
        memory.add_message("user", request.message)
        
        # Check if any skill can handle this query
        skill = get_skill_for_query(request.message)
        
        if skill:
            logger.info(f"Query handled by skill: {skill.name}")
            response_text = skill.execute(request.message)
        else:
            # Use AI brain for general queries
            conversation_context = memory.get_conversation_context()
            response_text = brain.think(request.message, conversation_context)
        
        # Add assistant response to memory
        memory.add_message("assistant", response_text)
        
        # Prepare response
        return ChatResponse(
            response=response_text,
            conversation_id=request.conversation_id or "default",
            model_used=brain.model,
            timestamp=datetime.now().isoformat(),
            success=True
        )
        
    except Exception as e:
        logger.error(f"Chat error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/chat/rag", response_model=ChatResponse)
async def chat_with_rag(request: ChatRequest):
    """
    Handle text-based chat interactions with RAG context injection.
    Searches the knowledge base and uses relevant documents to enhance the response.
    
    Args:
        request: Chat request with message
        
    Returns:
        ChatResponse: AI response enhanced with RAG context
    """
    try:
        logger.info(f"RAG-enhanced chat request: {request.message}")
        
        # Import RAG components
        from core.rag import create_retriever
        
        # Add user message to memory
        memory.add_message("user", request.message)
        
        # Search for relevant documents
        retriever = create_retriever("documents")
        rag_results = retriever.search(
            query=request.message,
            n_results=5,
            preprocess_query=True
        )
        
        logger.info(f"Found {len(rag_results)} relevant documents")
        
        # Use AI brain with RAG context
        conversation_context = memory.get_conversation_context()
        response_text = brain.think(
            request.message,
            conversation_context,
            rag_context=rag_results
        )
        
        # Add assistant response to memory
        memory.add_message("assistant", response_text)
        
        # Prepare response with RAG metadata
        return ChatResponse(
            response=response_text,
            conversation_id=request.conversation_id or "default",
            model_used=brain.model,
            timestamp=datetime.now().isoformat(),
            success=True,
            metadata={
                "rag_enabled": True,
                "documents_used": len(rag_results),
                "sources": [
                    {
                        "filename": r.get('metadata', {}).get('filename'),
                        "similarity": r.get('similarity')
                    }
                    for r in rag_results[:3]  # Top 3 sources
                ]
            }
        )
        
    except Exception as e:
        logger.error(f"RAG chat error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/voice", response_model=VoiceResponse)
async def voice(request: VoiceRequest):
    """
    Handle voice-based interactions.
    
    Args:
        request: Voice request with options
        
    Returns:
        VoiceResponse: Transcription and response
    """
    try:
        logger.info("Voice request received")
        
        # Listen to microphone if requested
        if request.use_microphone:
            transcribed_text = voice_engine.listen()
            
            if not transcribed_text:
                return VoiceResponse(
                    transcribed_text="",
                    response="I couldn't hear anything. Please try again.",
                    audio_played=False,
                    success=False
                )
        else:
            # In a real implementation, decode audio_data here
            raise HTTPException(status_code=400, detail="Audio data processing not yet implemented")
        
        logger.info(f"Transcribed: {transcribed_text}")
        
        # Add user message to memory
        memory.add_message("user", transcribed_text)
        
        # Check if any skill can handle this query
        skill = get_skill_for_query(transcribed_text)
        
        if skill:
            logger.info(f"Query handled by skill: {skill.name}")
            response_text = skill.execute(transcribed_text)
        else:
            # Use AI brain for general queries
            conversation_context = memory.get_conversation_context()
            response_text = brain.think(transcribed_text, conversation_context)
        
        # Add assistant response to memory
        memory.add_message("assistant", response_text)
        
        # Speak the response if requested
        audio_played = False
        if request.speak_response:
            audio_played = voice_engine.speak(response_text)
        
        return VoiceResponse(
            transcribed_text=transcribed_text,
            response=response_text,
            audio_played=audio_played,
            success=True
        )
        
    except Exception as e:
        logger.error(f"Voice error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/status", response_model=StatusResponse)
async def get_status():
    """
    Get system status and health check.
    
    Returns:
        StatusResponse: System status information
    """
    try:
        # Calculate uptime
        uptime_seconds = int(time.time() - SERVER_START_TIME)
        hours = uptime_seconds // 3600
        minutes = (uptime_seconds % 3600) // 60
        uptime_str = f"{hours}h {minutes}m"
        
        # Check Ollama connection
        ollama_connected = brain.is_connected()
        
        # Get memory stats
        memory_stats = memory.get_stats()
        
        return StatusResponse(
            status="online",
            version="1.0.0",
            ollama_connected=ollama_connected,
            model_available=brain.model,
            memory_size=memory_stats["total_messages"],
            uptime=uptime_str
        )
        
    except Exception as e:
        logger.error(f"Status error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/history", response_model=HistoryResponse)
async def get_history(limit: int = None):
    """
    Retrieve conversation history.
    
    Args:
        limit: Optional limit on number of messages
        
    Returns:
        HistoryResponse: Conversation history
    """
    try:
        messages = memory.get_history(limit=limit)
        
        # Convert to Message schema
        message_objects = [
            Message(
                role=msg["role"],
                content=msg["content"],
                timestamp=msg["timestamp"]
            )
            for msg in messages
        ]
        
        return HistoryResponse(
            messages=message_objects,
            total_messages=len(message_objects)
        )
        
    except Exception as e:
        logger.error(f"History error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/history", response_model=ClearResponse)
async def clear_history():
    """
    Clear conversation history.
    
    Returns:
        ClearResponse: Operation result
    """
    try:
        cleared_count = memory.clear()
        
        return ClearResponse(
            success=True,
            message="Conversation history cleared successfully",
            cleared_count=cleared_count
        )
        
    except Exception as e:
        logger.error(f"Clear history error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
