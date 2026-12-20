"""
Vosk Fallback API Routes for JARVIS v2.0

Provides endpoints for managing Vosk speech recognition fallback:
- Model management and download status
- Language configuration
- Transcription testing
- Fallback health checks
"""

from fastapi import APIRouter, HTTPException, UploadFile, File
from pydantic import BaseModel
from typing import Optional, List, Dict
import logging

from ..core.vosk_fallback import (
    VoskModelManager,
    VoskFallbackRecognizer,
    create_vosk_fallback
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/vosk", tags=["vosk"])


# Request/Response Models
class ModelInfo(BaseModel):
    """Model information"""
    language: str
    size: str
    name: str
    url: str
    size_mb: int
    installed: bool


class ModelDownloadRequest(BaseModel):
    """Request to download a model"""
    language: str = "en"
    size: str = "small"


class TranscriptionRequest(BaseModel):
    """Request for audio transcription"""
    language: str = "en"
    model_size: str = "small"


class TranscriptionResponse(BaseModel):
    """Transcription result"""
    success: bool
    text: Optional[str] = None
    language: str
    error: Optional[str] = None


class VoskStatusResponse(BaseModel):
    """Vosk fallback status"""
    available: bool
    installed_models: List[str]
    available_languages: List[str]
    default_language: str


# Global model manager
model_manager = VoskModelManager()


@router.get("/status", response_model=VoskStatusResponse)
async def get_vosk_status():
    """
    Get Vosk fallback status and available models.
    """
    try:
        # Check installed models
        installed_models = []
        for lang in VoskModelManager.MODELS.keys():
            for size in VoskModelManager.MODELS[lang].keys():
                model_info = VoskModelManager.MODELS[lang][size]
                model_path = model_manager.models_dir / model_info["name"]
                
                if model_path.exists() and (model_path / "am").exists():
                    installed_models.append(f"{lang}-{size}")
        
        return VoskStatusResponse(
            available=True,
            installed_models=installed_models,
            available_languages=list(VoskModelManager.MODELS.keys()),
            default_language="en"
        )
        
    except Exception as e:
        logger.error(f"Error getting Vosk status: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/models", response_model=List[ModelInfo])
async def list_models():
    """
    List all available Vosk models.
    """
    try:
        models = []
        
        for lang, sizes in VoskModelManager.MODELS.items():
            for size, info in sizes.items():
                model_path = model_manager.models_dir / info["name"]
                installed = model_path.exists() and (model_path / "am").exists()
                
                models.append(ModelInfo(
                    language=lang,
                    size=size,
                    name=info["name"],
                    url=info["url"],
                    size_mb=info["size_mb"],
                    installed=installed
                ))
        
        return models
        
    except Exception as e:
        logger.error(f"Error listing models: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/models/download")
async def download_model(request: ModelDownloadRequest):
    """
    Download a Vosk model for specified language.
    
    This may take several minutes for large models.
    """
    try:
        logger.info(f"Starting download for {request.language}-{request.size}")
        
        # Trigger download
        model_path = model_manager.get_model_path(
            language=request.language,
            size=request.size
        )
        
        if not model_path:
            raise HTTPException(
                status_code=400,
                detail=f"Model not available for {request.language}-{request.size}"
            )
        
        return {
            "success": True,
            "message": f"Model downloaded successfully",
            "language": request.language,
            "size": request.size,
            "path": str(model_path)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error downloading model: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/models/check")
async def check_model(request: ModelDownloadRequest):
    """
    Check if a model is installed without downloading.
    """
    try:
        if request.language not in VoskModelManager.MODELS:
            raise HTTPException(
                status_code=400,
                detail=f"Language '{request.language}' not supported"
            )
        
        if request.size not in VoskModelManager.MODELS[request.language]:
            raise HTTPException(
                status_code=400,
                detail=f"Size '{request.size}' not available for '{request.language}'"
            )
        
        model_info = VoskModelManager.MODELS[request.language][request.size]
        model_path = model_manager.models_dir / model_info["name"]
        installed = model_path.exists() and (model_path / "am").exists()
        
        return {
            "language": request.language,
            "size": request.size,
            "installed": installed,
            "path": str(model_path) if installed else None,
            "size_mb": model_info["size_mb"]
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error checking model: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/transcribe", response_model=TranscriptionResponse)
async def transcribe_audio(
    file: UploadFile = File(...),
    language: str = "en",
    model_size: str = "small"
):
    """
    Transcribe audio file using Vosk.
    
    Audio must be WAV format, 16kHz, mono, 16-bit PCM.
    """
    try:
        # Validate file type
        if not file.filename.endswith('.wav'):
            raise HTTPException(
                status_code=400,
                detail="Only WAV files are supported"
            )
        
        # Create recognizer
        recognizer = create_vosk_fallback(
            language=language,
            model_size=model_size,
            sample_rate=16000
        )
        
        if not recognizer:
            raise HTTPException(
                status_code=503,
                detail="Failed to initialize Vosk recognizer"
            )
        
        # Save uploaded file temporarily
        import tempfile
        import os
        
        with tempfile.NamedTemporaryFile(delete=False, suffix='.wav') as tmp_file:
            content = await file.read()
            tmp_file.write(content)
            tmp_path = tmp_file.name
        
        try:
            # Transcribe
            results = recognizer.transcribe_file(tmp_path)
            
            # Combine results
            text = " ".join([r.get("text", "") for r in results])
            
            return TranscriptionResponse(
                success=True,
                text=text.strip(),
                language=language
            )
            
        finally:
            # Clean up temp file
            os.unlink(tmp_path)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Transcription error: {e}")
        return TranscriptionResponse(
            success=False,
            text=None,
            language=language,
            error=str(e)
        )


@router.get("/test")
async def test_vosk():
    """
    Test Vosk fallback functionality.
    """
    try:
        # Try to create recognizer
        recognizer = create_vosk_fallback(language="en", model_size="small")
        
        if not recognizer:
            return {
                "success": False,
                "message": "Failed to create Vosk recognizer",
                "available": False
            }
        
        return {
            "success": True,
            "message": "Vosk fallback is operational",
            "available": recognizer.is_available(),
            "language": recognizer.language,
            "model_size": recognizer.model_size,
            "sample_rate": recognizer.sample_rate
        }
        
    except Exception as e:
        logger.error(f"Vosk test error: {e}")
        return {
            "success": False,
            "message": str(e),
            "available": False
        }


@router.delete("/models/{language}/{size}")
async def delete_model(language: str, size: str):
    """
    Delete a downloaded model to free disk space.
    """
    try:
        if language not in VoskModelManager.MODELS:
            raise HTTPException(
                status_code=400,
                detail=f"Language '{language}' not supported"
            )
        
        if size not in VoskModelManager.MODELS[language]:
            raise HTTPException(
                status_code=400,
                detail=f"Size '{size}' not available for '{language}'"
            )
        
        model_info = VoskModelManager.MODELS[language][size]
        model_path = model_manager.models_dir / model_info["name"]
        
        if not model_path.exists():
            raise HTTPException(
                status_code=404,
                detail="Model not installed"
            )
        
        # Delete model directory
        import shutil
        shutil.rmtree(model_path)
        
        logger.info(f"Deleted model: {language}-{size}")
        
        return {
            "success": True,
            "message": f"Model {language}-{size} deleted successfully",
            "freed_mb": model_info["size_mb"]
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting model: {e}")
        raise HTTPException(status_code=500, detail=str(e))
