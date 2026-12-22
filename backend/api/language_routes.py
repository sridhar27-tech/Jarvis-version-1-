"""
Multi-language API Routes for JARVIS v2.0

Endpoints for language detection, translation, and multi-language voice support.

Supported Languages:
- English, Spanish, French, German, Hindi
- Italian, Portuguese, Russian, Japanese, Chinese, Korean, Arabic
"""

from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import Optional, List, Dict
from sqlalchemy.orm import Session
import logging

from ..core.multilanguage_manager import get_multilanguage_manager, LanguageInfo
from ..core.language_detector import get_language_detector, LanguageDetectionResult
from ..core.coqui_tts import create_coqui_tts
from database import get_db
from auth import get_current_user

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/languages", tags=["languages"])


# Request/Response Models
class DetectLanguageRequest(BaseModel):
    """Request to detect language"""
    text: str


class DetectLanguageResponse(BaseModel):
    """Language detection response"""
    language_code: str
    language_name: str
    confidence: float
    detected_text: str


class EnhancedDetectionRequest(BaseModel):
    """Request for enhanced language detection"""
    text: str
    use_ensemble: bool = True
    min_length: int = 10


class EnhancedDetectionResponse(BaseModel):
    """Enhanced language detection response"""
    language_code: str
    language_name: str
    confidence: float
    method: str
    alternatives: List[Dict[str, float]] = []
    detected_text: str


class AudioDetectionRequest(BaseModel):
    """Request for audio-based language detection"""
    transcriptions: List[str]
    weights: Optional[List[float]] = None


class TranslateRequest(BaseModel):
    """Request to translate text"""
    text: str
    target_language: str
    source_language: Optional[str] = None


class TranslateResponse(BaseModel):
    """Translation response"""
    original_text: str
    translated_text: str
    source_language: str
    target_language: str


class LanguageInfoResponse(BaseModel):
    """Language information response"""
    code: str
    name: str
    native_name: str
    rtl: bool
    tts_supported: bool
    stt_supported: bool
    variants: List[str]


class PhraseRequest(BaseModel):
    """Request for common phrase"""
    phrase_key: str
    language_code: str = "en"


class PhraseResponse(BaseModel):
    """Common phrase response"""
    phrase_key: str
    language_code: str
    phrase: str


class LanguageStatistics(BaseModel):
    """Language statistics"""
    total_languages: int
    tts_supported: int
    stt_supported: int
    rtl_languages: int
    translation_available: bool
    detection_available: bool


# Routes
@router.post("/detect", response_model=DetectLanguageResponse)
async def detect_language(
    request: DetectLanguageRequest,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Detect language of text using basic detection.
    
    Returns language code, name, and confidence score.
    For enhanced detection with multiple backends, use /detect/enhanced
    """
    try:
        manager = get_multilanguage_manager()
        
        # Detect language
        lang_code, confidence = manager.detect_language(request.text)
        
        # Get language info
        lang_info = manager.get_language_info(lang_code)
        
        if not lang_info:
            raise HTTPException(
                status_code=500,
                detail=f"Language info not found for: {lang_code}"
            )
        
        return DetectLanguageResponse(
            language_code=lang_code,
            language_name=lang_info.name,
            confidence=confidence,
            detected_text=request.text[:100]  # First 100 chars
        )
        
    except Exception as e:
        logger.error(f"Language detection failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/detect/enhanced", response_model=EnhancedDetectionResponse)
async def detect_language_enhanced(
    request: EnhancedDetectionRequest,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Enhanced language detection with multiple backends and ensemble detection.
    
    Uses langdetect, langid, and polyglot (if available) for higher accuracy.
    Returns alternatives and detection method used.
    """
    try:
        detector = get_language_detector()
        manager = get_multilanguage_manager()
        
        # Detect language using enhanced detector
        result = detector.detect(
            text=request.text,
            ensemble=request.use_ensemble,
            min_length=request.min_length
        )
        
        # Get language info
        lang_info = manager.get_language_info(result.language)
        
        if not lang_info:
            raise HTTPException(
                status_code=500,
                detail=f"Language info not found for: {result.language}"
            )
        
        # Format alternatives
        alternatives = [
            {"language": lang, "confidence": conf}
            for lang, conf in result.alternatives
        ]
        
        return EnhancedDetectionResponse(
            language_code=result.language,
            language_name=lang_info.name,
            confidence=result.confidence,
            method=result.method,
            alternatives=alternatives,
            detected_text=request.text[:100]
        )
        
    except Exception as e:
        logger.error(f"Enhanced language detection failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/detect/audio", response_model=EnhancedDetectionResponse)
async def detect_language_from_audio(
    request: AudioDetectionRequest,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Detect language from multiple audio transcriptions.
    
    Useful when you have multiple transcriptions of the same audio
    or consecutive audio segments. Aggregates results for higher accuracy.
    """
    try:
        detector = get_language_detector()
        manager = get_multilanguage_manager()
        
        # Detect language from audio transcriptions
        result = detector.detect_from_audio_text(
            transcriptions=request.transcriptions,
            weights=request.weights
        )
        
        # Get language info
        lang_info = manager.get_language_info(result.language)
        
        if not lang_info:
            raise HTTPException(
                status_code=500,
                detail=f"Language info not found for: {result.language}"
            )
        
        # Format alternatives
        alternatives = [
            {"language": lang, "confidence": conf}
            for lang, conf in result.alternatives
        ]
        
        # Combine transcriptions for display
        combined_text = " | ".join(request.transcriptions)
        
        return EnhancedDetectionResponse(
            language_code=result.language,
            language_name=lang_info.name,
            confidence=result.confidence,
            method=result.method,
            alternatives=alternatives,
            detected_text=combined_text[:100]
        )
        
    except Exception as e:
        logger.error(f"Audio language detection failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/detect/statistics")
async def get_detector_statistics(
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get language detector statistics.
    
    Returns information about available detection backends,
    cache size, and detection capabilities.
    """
    try:
        detector = get_language_detector()
        
        # Get statistics
        stats = detector.get_statistics()
        
        return {
            "detectors": stats["detectors_available"],
            "num_detectors": stats["num_detectors"],
            "cache_size": stats["cache_size"],
            "cache_max_size": stats["cache_max_size"],
            "ensemble_available": stats["num_detectors"] > 1
        }
        
    except Exception as e:
        logger.error(f"Failed to get detector statistics: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/detect/cache/clear")
async def clear_detection_cache(
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Clear language detection cache.
    
    Useful for freeing memory or forcing fresh detections.
    """
    try:
        detector = get_language_detector()
        
        # Clear cache
        detector.clear_cache()
        
        logger.info("Detection cache cleared")
        
        return {
            "success": True,
            "message": "Detection cache cleared"
        }
        
    except Exception as e:
        logger.error(f"Failed to clear cache: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/translate", response_model=TranslateResponse)
async def translate_text(
    request: TranslateRequest,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Translate text from one language to another.
    
    If source_language is not provided, it will be auto-detected.
    """
    try:
        manager = get_multilanguage_manager()
        
        # Detect source language if not provided
        if request.source_language is None:
            source_lang, _ = manager.detect_language(request.text)
        else:
            source_lang = manager.normalize_language_code(request.source_language)
        
        # Normalize target language
        target_lang = manager.normalize_language_code(request.target_language)
        
        # Translate
        translated = manager.translate(
            text=request.text,
            target_language=target_lang,
            source_language=source_lang
        )
        
        return TranslateResponse(
            original_text=request.text,
            translated_text=translated,
            source_language=source_lang,
            target_language=target_lang
        )
        
    except Exception as e:
        logger.error(f"Translation failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/list", response_model=List[LanguageInfoResponse])
async def list_languages(
    tts_only: bool = False,
    stt_only: bool = False,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    List all supported languages.
    
    Use filters to get only languages with TTS or STT support.
    """
    try:
        manager = get_multilanguage_manager()
        
        # Get languages
        languages = manager.list_languages(
            tts_only=tts_only,
            stt_only=stt_only
        )
        
        # Convert to response models
        return [
            LanguageInfoResponse(
                code=lang.code,
                name=lang.name,
                native_name=lang.native_name,
                rtl=lang.rtl,
                tts_supported=lang.tts_supported,
                stt_supported=lang.stt_supported,
                variants=lang.variants or []
            )
            for lang in languages
        ]
        
    except Exception as e:
        logger.error(f"Failed to list languages: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{language_code}", response_model=LanguageInfoResponse)
async def get_language_info(
    language_code: str,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get detailed information about a specific language.
    """
    try:
        manager = get_multilanguage_manager()
        
        # Normalize language code
        lang_code = manager.normalize_language_code(language_code)
        
        # Get language info
        lang_info = manager.get_language_info(lang_code)
        
        if not lang_info:
            raise HTTPException(
                status_code=404,
                detail=f"Language not found: {language_code}"
            )
        
        return LanguageInfoResponse(
            code=lang_info.code,
            name=lang_info.name,
            native_name=lang_info.native_name,
            rtl=lang_info.rtl,
            tts_supported=lang_info.tts_supported,
            stt_supported=lang_info.stt_supported,
            variants=lang_info.variants or []
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get language info: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/phrase", response_model=PhraseResponse)
async def get_phrase(
    request: PhraseRequest,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get common phrase in specified language.
    
    Available phrase keys:
    - greeting
    - goodbye
    - thank_you
    - yes
    - no
    - help
    - listening
    - error
    """
    try:
        manager = get_multilanguage_manager()
        
        # Normalize language code
        lang_code = manager.normalize_language_code(request.language_code)
        
        # Get phrase
        phrase = manager.get_phrase(request.phrase_key, lang_code)
        
        return PhraseResponse(
            phrase_key=request.phrase_key,
            language_code=lang_code,
            phrase=phrase
        )
        
    except Exception as e:
        logger.error(f"Failed to get phrase: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/phrases/{language_code}")
async def get_all_phrases(
    language_code: str,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get all common phrases for a language.
    """
    try:
        manager = get_multilanguage_manager()
        
        # Normalize language code
        lang_code = manager.normalize_language_code(language_code)
        
        # Get all phrase keys
        phrase_keys = ["greeting", "goodbye", "thank_you", "yes", "no", "help", "listening", "error"]
        
        # Get all phrases
        phrases = {
            key: manager.get_phrase(key, lang_code)
            for key in phrase_keys
        }
        
        return {
            "language_code": lang_code,
            "phrases": phrases,
            "total": len(phrases)
        }
        
    except Exception as e:
        logger.error(f"Failed to get phrases: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/tts/model/{language_code}")
async def get_tts_model_for_language(
    language_code: str,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get recommended TTS model for language.
    """
    try:
        manager = get_multilanguage_manager()
        
        # Normalize language code
        lang_code = manager.normalize_language_code(language_code)
        
        # Get TTS model
        model_name = manager.get_tts_model(lang_code)
        
        # Get language info
        lang_info = manager.get_language_info(lang_code)
        
        return {
            "language_code": lang_code,
            "language_name": lang_info.name if lang_info else "Unknown",
            "tts_model": model_name,
            "tts_supported": lang_info.tts_supported if lang_info else False
        }
        
    except Exception as e:
        logger.error(f"Failed to get TTS model: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/statistics", response_model=LanguageStatistics)
async def get_language_statistics(
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get language support statistics.
    """
    try:
        manager = get_multilanguage_manager()
        
        # Get statistics
        stats = manager.get_statistics()
        
        return LanguageStatistics(**stats)
        
    except Exception as e:
        logger.error(f"Failed to get statistics: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/test")
async def test_language_support(
    language_code: str = "en",
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Test language support (detection, translation, TTS).
    """
    try:
        manager = get_multilanguage_manager()
        
        # Normalize language code
        lang_code = manager.normalize_language_code(language_code)
        
        # Get language info
        lang_info = manager.get_language_info(lang_code)
        
        if not lang_info:
            raise HTTPException(
                status_code=404,
                detail=f"Language not found: {language_code}"
            )
        
        # Test detection
        test_text = manager.get_phrase("greeting", lang_code)
        detected_lang, confidence = manager.detect_language(test_text)
        
        # Test TTS availability
        tts_available = False
        try:
            tts_model = manager.get_tts_model(lang_code)
            if tts_model:
                tts_available = True
        except Exception:
            pass
        
        return {
            "success": True,
            "language_code": lang_code,
            "language_name": lang_info.name,
            "native_name": lang_info.native_name,
            "tests": {
                "detection": {
                    "test_text": test_text,
                    "detected_lang": detected_lang,
                    "confidence": confidence,
                    "correct": detected_lang == lang_code
                },
                "tts": {
                    "supported": lang_info.tts_supported,
                    "available": tts_available,
                    "model": manager.get_tts_model(lang_code) if tts_available else None
                },
                "stt": {
                    "supported": lang_info.stt_supported
                }
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Language test failed: {e}")
        return {
            "success": False,
            "language_code": language_code,
            "error": str(e)
        }


@router.post("/normalize")
async def normalize_language_code(
    code: str,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Normalize language code (e.g., 'en-US' -> 'en').
    """
    try:
        manager = get_multilanguage_manager()
        
        # Normalize
        normalized = manager.normalize_language_code(code)
        
        # Get language info
        lang_info = manager.get_language_info(normalized)
        
        return {
            "original_code": code,
            "normalized_code": normalized,
            "language_name": lang_info.name if lang_info else "Unknown",
            "supported": lang_info is not None
        }
        
    except Exception as e:
        logger.error(f"Failed to normalize language code: {e}")
        raise HTTPException(status_code=500, detail=str(e))
