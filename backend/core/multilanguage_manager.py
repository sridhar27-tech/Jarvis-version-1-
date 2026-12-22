"""
Multi-language Manager for JARVIS v2.0

Comprehensive multi-language support with:
- Language detection
- Text translation
- Language-specific TTS
- Language preferences per user
- Support for 10+ languages

Supported Languages:
- English (en)
- Spanish (es)
- French (fr)
- German (de)
- Hindi (hi)
- Italian (it)
- Portuguese (pt)
- Russian (ru)
- Japanese (ja)
- Chinese (zh)
"""

import logging
from typing import Optional, Dict, List, Tuple
from dataclasses import dataclass
import json

logger = logging.getLogger(__name__)


@dataclass
class LanguageInfo:
    """Language information"""
    code: str
    name: str
    native_name: str
    rtl: bool = False  # Right-to-left writing
    tts_supported: bool = True
    stt_supported: bool = True
    variants: List[str] = None
    
    def __post_init__(self):
        if self.variants is None:
            self.variants = []


class MultiLanguageManager:
    """
    Manager for multi-language support in JARVIS.
    """
    
    # Language definitions
    LANGUAGES = {
        "en": LanguageInfo(
            code="en",
            name="English",
            native_name="English",
            variants=["en-US", "en-GB", "en-AU", "en-CA"]
        ),
        "es": LanguageInfo(
            code="es",
            name="Spanish",
            native_name="Español",
            variants=["es-ES", "es-MX", "es-AR"]
        ),
        "fr": LanguageInfo(
            code="fr",
            name="French",
            native_name="Français",
            variants=["fr-FR", "fr-CA", "fr-BE"]
        ),
        "de": LanguageInfo(
            code="de",
            name="German",
            native_name="Deutsch",
            variants=["de-DE", "de-AT", "de-CH"]
        ),
        "hi": LanguageInfo(
            code="hi",
            name="Hindi",
            native_name="हिन्दी",
            variants=["hi-IN"]
        ),
        "it": LanguageInfo(
            code="it",
            name="Italian",
            native_name="Italiano",
            variants=["it-IT"]
        ),
        "pt": LanguageInfo(
            code="pt",
            name="Portuguese",
            native_name="Português",
            variants=["pt-BR", "pt-PT"]
        ),
        "ru": LanguageInfo(
            code="ru",
            name="Russian",
            native_name="Русский",
            variants=["ru-RU"]
        ),
        "ja": LanguageInfo(
            code="ja",
            name="Japanese",
            native_name="日本語",
            variants=["ja-JP"]
        ),
        "zh": LanguageInfo(
            code="zh",
            name="Chinese",
            native_name="中文",
            variants=["zh-CN", "zh-TW", "zh-HK"]
        ),
        "ko": LanguageInfo(
            code="ko",
            name="Korean",
            native_name="한국어",
            variants=["ko-KR"]
        ),
        "ar": LanguageInfo(
            code="ar",
            name="Arabic",
            native_name="العربية",
            rtl=True,
            variants=["ar-SA", "ar-EG", "ar-AE"]
        )
    }
    
    # Common phrases in different languages
    COMMON_PHRASES = {
        "en": {
            "greeting": "Hello",
            "goodbye": "Goodbye",
            "thank_you": "Thank you",
            "yes": "Yes",
            "no": "No",
            "help": "Help",
            "listening": "I'm listening",
            "error": "I'm sorry, I didn't understand that"
        },
        "es": {
            "greeting": "Hola",
            "goodbye": "Adiós",
            "thank_you": "Gracias",
            "yes": "Sí",
            "no": "No",
            "help": "Ayuda",
            "listening": "Estoy escuchando",
            "error": "Lo siento, no entendí eso"
        },
        "fr": {
            "greeting": "Bonjour",
            "goodbye": "Au revoir",
            "thank_you": "Merci",
            "yes": "Oui",
            "no": "Non",
            "help": "Aide",
            "listening": "J'écoute",
            "error": "Désolé, je n'ai pas compris"
        },
        "de": {
            "greeting": "Hallo",
            "goodbye": "Auf Wiedersehen",
            "thank_you": "Danke",
            "yes": "Ja",
            "no": "Nein",
            "help": "Hilfe",
            "listening": "Ich höre zu",
            "error": "Entschuldigung, das habe ich nicht verstanden"
        },
        "hi": {
            "greeting": "नमस्ते",
            "goodbye": "अलविदा",
            "thank_you": "धन्यवाद",
            "yes": "हाँ",
            "no": "नहीं",
            "help": "मदद",
            "listening": "मैं सुन रहा हूँ",
            "error": "क्षमा करें, मैं समझ नहीं पाया"
        },
        "it": {
            "greeting": "Ciao",
            "goodbye": "Arrivederci",
            "thank_you": "Grazie",
            "yes": "Sì",
            "no": "No",
            "help": "Aiuto",
            "listening": "Sto ascoltando",
            "error": "Mi dispiace, non ho capito"
        },
        "pt": {
            "greeting": "Olá",
            "goodbye": "Adeus",
            "thank_you": "Obrigado",
            "yes": "Sim",
            "no": "Não",
            "help": "Ajuda",
            "listening": "Estou ouvindo",
            "error": "Desculpe, não entendi"
        },
        "ru": {
            "greeting": "Привет",
            "goodbye": "До свидания",
            "thank_you": "Спасибо",
            "yes": "Да",
            "no": "Нет",
            "help": "Помощь",
            "listening": "Я слушаю",
            "error": "Извините, я не понял"
        },
        "ja": {
            "greeting": "こんにちは",
            "goodbye": "さようなら",
            "thank_you": "ありがとう",
            "yes": "はい",
            "no": "いいえ",
            "help": "助けて",
            "listening": "聞いています",
            "error": "申し訳ございません、理解できませんでした"
        },
        "zh": {
            "greeting": "你好",
            "goodbye": "再见",
            "thank_you": "谢谢",
            "yes": "是",
            "no": "不",
            "help": "帮助",
            "listening": "我在听",
            "error": "对不起，我没听懂"
        }
    }
    
    def __init__(self):
        """Initialize multi-language manager"""
        self.default_language = "en"
        self._detector = None
        self._translator = None
        
        logger.info("Multi-language manager initialized")
    
    def detect_language(self, text: str) -> Tuple[str, float]:
        """
        Detect language of text.
        
        Args:
            text: Text to analyze
            
        Returns:
            Tuple of (language_code, confidence)
        """
        try:
            # Try to use langdetect library
            if self._detector is None:
                try:
                    from langdetect import detect, detect_langs
                    self._detector = detect_langs
                except ImportError:
                    logger.warning("langdetect not installed, using heuristic detection")
                    self._detector = False
            
            if self._detector and self._detector is not False:
                # Use langdetect
                detections = self._detector(text)
                
                if detections:
                    lang_code = detections[0].lang
                    confidence = detections[0].prob
                    
                    # Normalize language code
                    if lang_code in self.LANGUAGES:
                        return (lang_code, confidence)
                    else:
                        # Try to map to supported language
                        base_lang = lang_code.split('-')[0]
                        if base_lang in self.LANGUAGES:
                            return (base_lang, confidence * 0.9)
                
            # Fallback: heuristic detection
            return self._heuristic_detect(text)
            
        except Exception as e:
            logger.error(f"Language detection failed: {e}")
            return (self.default_language, 0.5)
    
    def _heuristic_detect(self, text: str) -> Tuple[str, float]:
        """
        Heuristic language detection based on character sets.
        
        Args:
            text: Text to analyze
            
        Returns:
            Tuple of (language_code, confidence)
        """
        if not text:
            return (self.default_language, 0.5)
        
        # Count character types
        latin_chars = sum(1 for c in text if ord(c) < 0x0300)
        cyrillic_chars = sum(1 for c in text if 0x0400 <= ord(c) < 0x0500)
        arabic_chars = sum(1 for c in text if 0x0600 <= ord(c) < 0x0700)
        devanagari_chars = sum(1 for c in text if 0x0900 <= ord(c) < 0x0980)
        cjk_chars = sum(1 for c in text if 0x4E00 <= ord(c) < 0x9FFF)
        hiragana_chars = sum(1 for c in text if 0x3040 <= ord(c) < 0x30A0)
        
        total_chars = len(text)
        
        # Determine language based on character distribution
        if cyrillic_chars / total_chars > 0.3:
            return ("ru", 0.7)
        elif arabic_chars / total_chars > 0.3:
            return ("ar", 0.7)
        elif devanagari_chars / total_chars > 0.3:
            return ("hi", 0.7)
        elif hiragana_chars / total_chars > 0.1:
            return ("ja", 0.7)
        elif cjk_chars / total_chars > 0.3:
            return ("zh", 0.7)
        elif latin_chars / total_chars > 0.7:
            # Could be any Latin-based language, default to English
            return ("en", 0.5)
        
        return (self.default_language, 0.3)
    
    def translate(
        self,
        text: str,
        target_language: str,
        source_language: Optional[str] = None
    ) -> str:
        """
        Translate text to target language.
        
        Args:
            text: Text to translate
            target_language: Target language code
            source_language: Source language (auto-detect if None)
            
        Returns:
            Translated text
        """
        try:
            # Detect source language if not provided
            if source_language is None:
                source_language, _ = self.detect_language(text)
            
            # No translation needed if same language
            if source_language == target_language:
                return text
            
            # Try to use deep_translator library
            if self._translator is None:
                try:
                    from deep_translator import GoogleTranslator
                    self._translator = GoogleTranslator
                except ImportError:
                    logger.warning("deep_translator not installed, translation disabled")
                    self._translator = False
            
            if self._translator and self._translator is not False:
                translator = self._translator(source=source_language, target=target_language)
                translated = translator.translate(text)
                
                logger.info(f"Translated from {source_language} to {target_language}")
                return translated
            else:
                logger.warning("Translation not available, returning original text")
                return text
                
        except Exception as e:
            logger.error(f"Translation failed: {e}")
            return text
    
    def get_language_info(self, language_code: str) -> Optional[LanguageInfo]:
        """
        Get language information.
        
        Args:
            language_code: Language code
            
        Returns:
            LanguageInfo object or None
        """
        return self.LANGUAGES.get(language_code)
    
    def list_languages(
        self,
        tts_only: bool = False,
        stt_only: bool = False
    ) -> List[LanguageInfo]:
        """
        List all supported languages.
        
        Args:
            tts_only: Only return languages with TTS support
            stt_only: Only return languages with STT support
            
        Returns:
            List of LanguageInfo objects
        """
        languages = list(self.LANGUAGES.values())
        
        if tts_only:
            languages = [lang for lang in languages if lang.tts_supported]
        
        if stt_only:
            languages = [lang for lang in languages if lang.stt_supported]
        
        return languages
    
    def get_phrase(
        self,
        phrase_key: str,
        language_code: str = "en"
    ) -> str:
        """
        Get common phrase in specified language.
        
        Args:
            phrase_key: Phrase key (greeting, goodbye, etc.)
            language_code: Language code
            
        Returns:
            Phrase in specified language
        """
        if language_code not in self.COMMON_PHRASES:
            language_code = self.default_language
        
        phrases = self.COMMON_PHRASES[language_code]
        return phrases.get(phrase_key, phrase_key)
    
    def is_rtl(self, language_code: str) -> bool:
        """
        Check if language uses right-to-left writing.
        
        Args:
            language_code: Language code
            
        Returns:
            True if RTL language
        """
        lang_info = self.get_language_info(language_code)
        return lang_info.rtl if lang_info else False
    
    def normalize_language_code(self, code: str) -> str:
        """
        Normalize language code to base language.
        
        Args:
            code: Language code (e.g., 'en-US', 'en')
            
        Returns:
            Base language code (e.g., 'en')
        """
        # Handle locale codes like 'en-US'
        base_code = code.split('-')[0].split('_')[0].lower()
        
        if base_code in self.LANGUAGES:
            return base_code
        
        return self.default_language
    
    def get_tts_model(self, language_code: str) -> Optional[str]:
        """
        Get recommended TTS model for language.
        
        Args:
            language_code: Language code
            
        Returns:
            TTS model name or None
        """
        from .coqui_tts import CoquiTTSEngine
        
        # Normalize language code
        lang = self.normalize_language_code(language_code)
        
        # Map language to TTS model
        if lang == "en":
            return CoquiTTSEngine.MODELS["english"]["neural"]
        elif lang in ["es", "fr", "de", "hi"]:
            lang_name = {
                "es": "spanish",
                "fr": "french",
                "de": "german",
                "hi": "hindi"
            }[lang]
            return CoquiTTSEngine.MODELS[lang_name]["default"]
        
        # Default to multilingual model
        return CoquiTTSEngine.MODELS["multilingual"]["default"]
    
    def get_statistics(self) -> Dict:
        """
        Get language support statistics.
        
        Returns:
            Statistics dictionary
        """
        total_languages = len(self.LANGUAGES)
        tts_supported = sum(1 for lang in self.LANGUAGES.values() if lang.tts_supported)
        stt_supported = sum(1 for lang in self.LANGUAGES.values() if lang.stt_supported)
        rtl_languages = sum(1 for lang in self.LANGUAGES.values() if lang.rtl)
        
        return {
            "total_languages": total_languages,
            "tts_supported": tts_supported,
            "stt_supported": stt_supported,
            "rtl_languages": rtl_languages,
            "translation_available": self._translator is not False,
            "detection_available": self._detector is not False
        }


# Global manager instance
_multilanguage_manager: Optional[MultiLanguageManager] = None


def get_multilanguage_manager() -> MultiLanguageManager:
    """Get or create global multi-language manager"""
    global _multilanguage_manager
    
    if _multilanguage_manager is None:
        _multilanguage_manager = MultiLanguageManager()
    
    return _multilanguage_manager


# Test function
def test_multilanguage_manager():
    """Test multi-language manager functionality"""
    print("Testing Multi-language Manager...")
    
    manager = MultiLanguageManager()
    
    print(f"✅ Manager initialized")
    
    # Test language detection
    test_texts = {
        "Hello, how are you?": "en",
        "Hola, ¿cómo estás?": "es",
        "Bonjour, comment allez-vous?": "fr",
        "Hallo, wie geht es dir?": "de",
        "नमस्ते, आप कैसे हैं?": "hi"
    }
    
    print("\n🔍 Language Detection:")
    for text, expected in test_texts.items():
        detected, confidence = manager.detect_language(text)
        status = "✅" if detected == expected else "⚠️"
        print(f"   {status} '{text[:30]}...' -> {detected} ({confidence:.2f})")
    
    # Test phrases
    print("\n💬 Common Phrases:")
    for lang in ["en", "es", "fr", "de", "hi"]:
        greeting = manager.get_phrase("greeting", lang)
        print(f"   {lang}: {greeting}")
    
    # Test statistics
    print("\n📊 Statistics:")
    stats = manager.get_statistics()
    print(f"   Total languages: {stats['total_languages']}")
    print(f"   TTS supported: {stats['tts_supported']}")
    print(f"   STT supported: {stats['stt_supported']}")
    
    print("\n✨ Multi-language Manager test complete!")


if __name__ == "__main__":
    test_multilanguage_manager()
