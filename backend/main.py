"""
JARVIS AI Assistant - Main Application Entry Point
Starts the FastAPI server and initializes all core components.
"""

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from api.openapi import OPENAPI_TAGS, API_DESCRIPTION
from api.routes import router
from api.auth_routes import router as auth_router
from api.user_routes import router as user_router
from api.conversation_routes import router as conversation_router
from api.model_routes import router as model_router
from api.rag_routes import router as rag_router
from api.personality_routes import router as personality_router
from api.voice_routes import router as voice_router
from api.vosk_routes import router as vosk_router
from api.tts_routes import router as tts_router
from api.voice_cloning_routes import router as voice_cloning_router
from api.language_routes import router as language_router
from api.google_calendar_routes import router as google_calendar_router
from api.gmail_routes import router as gmail_router
from api.spotify_routes import router as spotify_router
from api.weather_routes import router as weather_router
from api.audio_routes import router as audio_router
from api.rss_routes import router as rss_router
from api.browser_routes import router as browser_router
from api.cache_routes import router as cache_router
from api.ws_routes import router as ws_router
from api.plugin_routes import router as plugin_router
from api.scheduler_routes import router as scheduler_router
from api.metrics_routes import router as metrics_router
from api.audit_routes import router as audit_router
from api.export_routes import router as export_router
from api.prompt_routes import router as prompt_router
from api.github_routes import router as github_router
from api.stream_routes import router as stream_router
from api.feature_flag_routes import router as feature_flag_router
from api.webhook_routes import router as webhook_router
from api.analytics_routes import router as analytics_router
from api.tag_routes import router as tag_router
from api.notification_routes import router as notification_router
from api.clipboard_routes import router as clipboard_router
from api.middleware import (
    RequestLoggingMiddleware,
    RateLimitMiddleware,
    ErrorHandlingMiddleware,
    CORSHeadersMiddleware
)
from config import settings
from database import init_db

# Initialize database
init_db()

# Create FastAPI application
app = FastAPI(
    title="JARVIS AI Assistant",
    description=API_DESCRIPTION,
    version="2.1.0",
    openapi_tags=OPENAPI_TAGS,
    docs_url="/docs",
    redoc_url="/redoc",
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all origins for development
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Add custom middleware (order matters - last added runs first)
app.add_middleware(CORSHeadersMiddleware)
app.add_middleware(ErrorHandlingMiddleware)
app.add_middleware(RequestLoggingMiddleware)
app.add_middleware(RateLimitMiddleware, requests_per_minute=60)

# Include API routes
app.include_router(router)
app.include_router(auth_router)
app.include_router(user_router)
app.include_router(conversation_router)
app.include_router(model_router)
app.include_router(rag_router)
app.include_router(personality_router)
app.include_router(voice_router)
app.include_router(vosk_router)
app.include_router(tts_router)
app.include_router(voice_cloning_router)
app.include_router(language_router)
app.include_router(google_calendar_router)
app.include_router(gmail_router)
app.include_router(spotify_router)
app.include_router(weather_router)
app.include_router(audio_router)
app.include_router(rss_router)
app.include_router(browser_router)
app.include_router(cache_router)
app.include_router(ws_router)
app.include_router(plugin_router)
app.include_router(scheduler_router)
app.include_router(metrics_router)
app.include_router(audit_router)
app.include_router(export_router)
app.include_router(prompt_router)
app.include_router(github_router)
app.include_router(stream_router)
app.include_router(feature_flag_router)
app.include_router(webhook_router)
app.include_router(analytics_router)
app.include_router(tag_router)
app.include_router(notification_router)
app.include_router(clipboard_router)

@app.get("/")
async def root():
    """Root endpoint - API health check"""
    return {
        "name": "JARVIS AI Assistant",
        "version": "2.1.0",
        "status": "online",
        "message": "Welcome to JARVIS v2.0. How may I assist you today?"
    }

if __name__ == "__main__":
    print("=" * 60)
    print("🤖 JARVIS AI Assistant v2.0.0")
    print("=" * 60)
    print(f"🚀 Starting server on {settings.HOST}:{settings.PORT}")
    print(f"📡 API documentation: http://{settings.HOST}:{settings.PORT}/docs")
    print(f"🧠 AI Model: {settings.OLLAMA_MODEL}")
    print(f"🔐 Authentication: JWT-based")
    print(f"🛡️  Rate Limit: 60 requests/minute")
    print("=" * 60)
    
    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level="info"
    )
