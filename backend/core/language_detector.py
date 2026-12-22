"""
Enhanced Language Detection for JARVIS v2.0

Advanced language detection with:
- Multiple detection backends (langdetect, langid, fasttext)
- Ensemble detection for higher accuracy
- Audio-based language detection
- Context-aware language detection
- Language switching based on detected language
- Confidence scoring and fallback mechanisms
"""

import logging
from typing import Optional, Dict, List, Tuple
from dataclasses import dataclass
from collections import Counter
import re

logger = logging.getLogger(__name__)


@dataclass
class LanguageDetectionResult:
    """Result of language detection"""
    language: str
    confidence: float
    method: str
    alternatives: List[Tuple[str, float]] = None
    
    def __post_init__(self):
        if self.alternatives is None:
            self.alternatives = []


class LanguageDetector:
    """
    Enhanced language detector with multiple backends.
    Uses ensemble detection for higher accuracy.
    """
    
    def __init__(self):
        """Initialize language detector"""
        self.detectors = {}
        self._init_detectors()
        self.detection_cache = {}
        self.cache_max_size = 1000
        
        logger.info("Language detector initialized")
    
    def _init_detectors(self):
        """Initialize all available detection backends"""
        # Try langdetect
        try:
            from langdetect import detect_langs
            self.detectors['langdetect'] = detect_langs
            logger.info("✓ langdetect backend loaded")
        except ImportError:
            logger.warning("langdetect not installed")
        
        # Try langid
        try:
            import langid
            langid.set_languages(['en', 'es', 'fr', 'de', 'hi', 'it', 'pt', 'ru', 'ja', 'zh', 'ko', 'ar'])
            self.detectors['langid'] = langid.classify
            logger.info("✓ langid backend loaded")
        except ImportError:
            logger.warning("langid not installed")
        
        # Try polyglot
        try:
            from polyglot.detect import Detector as PolyglotDetector
            self.detectors['polyglot'] = PolyglotDetector
            logger.info("✓ polyglot backend loaded")
        except ImportError:
            logger.warning("polyglot not installed")
        
        if not self.detectors:
            logger.warning("No language detection backends available. Using heuristic detection.")
    
    def detect(
        self,
        text: str,
        ensemble: bool = True,
        min_length: int = 10
    ) -> LanguageDetectionResult:
        """
        Detect language of text with high accuracy.
        
        Args:
            text: Text to analyze
            ensemble: Use ensemble of multiple detectors
            min_length: Minimum text length for detection
            
        Returns:
            LanguageDetectionResult object
        """
        if not text or len(text.strip()) < min_length:
            return LanguageDetectionResult(
                language="en",
                confidence=0.3,
                method="default",
                alternatives=[]
            )
        
        # Check cache
        cache_key = hash(text[:200])  # Use first 200 chars for cache key
        if cache_key in self.detection_cache:
            return self.detection_cache[cache_key]
        
        if ensemble and len(self.detectors) > 1:
            result = self._ensemble_detect(text)
        else:
            result = self._single_detect(text)
        
        # Cache result
        if len(self.detection_cache) >= self.cache_max_size:
            # Clear oldest entries
            self.detection_cache.clear()
        self.detection_cache[cache_key] = result
        
        return result
    
    def _single_detect(self, text: str) -> LanguageDetectionResult:
        """
        Detect language using a single detector.
        
        Args:
            text: Text to analyze
            
        Returns:
            LanguageDetectionResult object
        """
        # Try langdetect first (most accurate)
        if 'langdetect' in self.detectors:
            try:
                detections = self.detectors['langdetect'](text)
                
                if detections:
                    lang = detections[0].lang
                    confidence = detections[0].prob
                    
                    alternatives = [
                        (d.lang, d.prob) for d in detections[1:4]
                    ]
                    
                    return LanguageDetectionResult(
                        language=lang,
                        confidence=confidence,
                        method="langdetect",
                        alternatives=alternatives
                    )
            except Exception as e:
                logger.debug(f"langdetect failed: {e}")
        
        # Try langid
        if 'langid' in self.detectors:
            try:
                lang, confidence = self.detectors['langid'](text)
                
                return LanguageDetectionResult(
                    language=lang,
                    confidence=confidence,
                    method="langid",
                    alternatives=[]
                )
            except Exception as e:
                logger.debug(f"langid failed: {e}")
        
        # Try polyglot
        if 'polyglot' in self.detectors:
            try:
                detector = self.detectors['polyglot'](text)
                
                if detector.languages:
                    lang = detector.languages[0]
                    
                    return LanguageDetectionResult(
                        language=lang.code,
                        confidence=lang.confidence,
                        method="polyglot",
                        alternatives=[]
                    )
            except Exception as e:
                logger.debug(f"polyglot failed: {e}")
        
        # Fallback to heuristic
        lang, confidence = self._heuristic_detect(text)
        return LanguageDetectionResult(
            language=lang,
            confidence=confidence,
            method="heuristic",
            alternatives=[]
        )
    
    def _ensemble_detect(self, text: str) -> LanguageDetectionResult:
        """
        Detect language using ensemble of multiple detectors.
        
        Args:
            text: Text to analyze
            
        Returns:
            LanguageDetectionResult object with ensemble result
        """
        results = []
        
        # Collect results from all detectors
        for name, detector in self.detectors.items():
            try:
                if name == 'langdetect':
                    detections = detector(text)
                    if detections:
                        results.append((detections[0].lang, detections[0].prob, name))
                
                elif name == 'langid':
                    lang, confidence = detector(text)
                    results.append((lang, confidence, name))
                
                elif name == 'polyglot':
                    det = detector(text)
                    if det.languages:
                        lang = det.languages[0]
                        results.append((lang.code, lang.confidence, name))
                        
            except Exception as e:
                logger.debug(f"{name} detection failed: {e}")
        
        if not results:
            # No detectors worked, use heuristic
            lang, confidence = self._heuristic_detect(text)
            return LanguageDetectionResult(
                language=lang,
                confidence=confidence,
                method="heuristic",
                alternatives=[]
            )
        
        # Combine results using weighted voting
        language_votes = {}
        total_confidence = 0
        
        for lang, confidence, method in results:
            if lang not in language_votes:
                language_votes[lang] = 0
            language_votes[lang] += confidence
            total_confidence += confidence
        
        # Normalize
        if total_confidence > 0:
            for lang in language_votes:
                language_votes[lang] /= total_confidence
        
        # Get top result
        top_lang = max(language_votes.items(), key=lambda x: x[1])
        
        # Get alternatives
        alternatives = sorted(
            [(lang, conf) for lang, conf in language_votes.items() if lang != top_lang[0]],
            key=lambda x: x[1],
            reverse=True
        )[:3]
        
        return LanguageDetectionResult(
            language=top_lang[0],
            confidence=top_lang[1],
            method="ensemble",
            alternatives=alternatives
        )
    
    def _heuristic_detect(self, text: str) -> Tuple[str, float]:
        """
        Heuristic language detection based on character sets and patterns.
        
        Args:
            text: Text to analyze
            
        Returns:
            Tuple of (language_code, confidence)
        """
        if not text:
            return ("en", 0.5)
        
        # Remove punctuation and spaces for analysis
        text_cleaned = re.sub(r'[^\w\s]', '', text)
        
        # Count character types
        char_counts = {
            'latin': 0,
            'cyrillic': 0,
            'arabic': 0,
            'devanagari': 0,
            'cjk': 0,
            'hiragana': 0,
            'katakana': 0,
            'hangul': 0
        }
        
        for char in text_cleaned:
            code = ord(char)
            
            if 0x0020 <= code < 0x0300:
                char_counts['latin'] += 1
            elif 0x0400 <= code < 0x0500:
                char_counts['cyrillic'] += 1
            elif 0x0600 <= code < 0x0700:
                char_counts['arabic'] += 1
            elif 0x0900 <= code < 0x0980:
                char_counts['devanagari'] += 1
            elif 0x4E00 <= code < 0x9FFF:
                char_counts['cjk'] += 1
            elif 0x3040 <= code < 0x30A0:
                char_counts['hiragana'] += 1
            elif 0x30A0 <= code < 0x3100:
                char_counts['katakana'] += 1
            elif 0xAC00 <= code < 0xD7A4:
                char_counts['hangul'] += 1
        
        total_chars = sum(char_counts.values())
        if total_chars == 0:
            return ("en", 0.3)
        
        # Calculate proportions
        proportions = {k: v / total_chars for k, v in char_counts.items()}
        
        # Determine language
        if proportions['cyrillic'] > 0.3:
            return ("ru", min(0.8, proportions['cyrillic'] + 0.2))
        
        elif proportions['arabic'] > 0.3:
            return ("ar", min(0.8, proportions['arabic'] + 0.2))
        
        elif proportions['devanagari'] > 0.3:
            return ("hi", min(0.8, proportions['devanagari'] + 0.2))
        
        elif proportions['hangul'] > 0.3:
            return ("ko", min(0.8, proportions['hangul'] + 0.2))
        
        elif proportions['hiragana'] > 0.1 or proportions['katakana'] > 0.1:
            return ("ja", min(0.8, proportions['hiragana'] + proportions['katakana'] + 0.3))
        
        elif proportions['cjk'] > 0.3:
            return ("zh", min(0.8, proportions['cjk'] + 0.2))
        
        elif proportions['latin'] > 0.7:
            # Distinguish between Latin-based languages
            return self._detect_latin_language(text)
        
        return ("en", 0.3)
    
    def _detect_latin_language(self, text: str) -> Tuple[str, float]:
        """
        Detect specific Latin-based language using common words and patterns.
        
        Args:
            text: Text to analyze
            
        Returns:
            Tuple of (language_code, confidence)
        """
        text_lower = text.lower()
        
        # Common word patterns for different languages
        patterns = {
            'es': ['el', 'la', 'de', 'que', 'en', 'los', 'las', 'del', 'por', 'para', 'está', 'son'],
            'fr': ['le', 'la', 'de', 'et', 'en', 'les', 'des', 'un', 'une', 'dans', 'est', 'sont'],
            'de': ['der', 'die', 'das', 'und', 'ist', 'den', 'dem', 'des', 'ein', 'eine', 'nicht', 'ich'],
            'it': ['il', 'la', 'di', 'che', 'e', 'per', 'un', 'una', 'sono', 'è', 'del', 'della'],
            'pt': ['o', 'a', 'de', 'que', 'e', 'os', 'as', 'do', 'da', 'em', 'para', 'com', 'está', 'são']
        }
        
        # Count matches for each language
        word_list = text_lower.split()
        scores = {}
        
        for lang, words in patterns.items():
            score = sum(1 for w in word_list if w in words)
            if score > 0:
                scores[lang] = score / len(word_list)
        
        if scores:
            best_lang = max(scores.items(), key=lambda x: x[1])
            return (best_lang[0], min(0.7, best_lang[1] * 2))
        
        # Default to English
        return ("en", 0.5)
    
    def detect_from_audio_text(
        self,
        transcriptions: List[str],
        weights: Optional[List[float]] = None
    ) -> LanguageDetectionResult:
        """
        Detect language from multiple transcriptions (e.g., from audio).
        
        Args:
            transcriptions: List of text transcriptions
            weights: Optional weights for each transcription
            
        Returns:
            LanguageDetectionResult with aggregated result
        """
        if not transcriptions:
            return LanguageDetectionResult(
                language="en",
                confidence=0.3,
                method="default",
                alternatives=[]
            )
        
        # Default equal weights
        if weights is None:
            weights = [1.0] * len(transcriptions)
        
        # Detect language for each transcription
        results = []
        for text, weight in zip(transcriptions, weights):
            result = self.detect(text, ensemble=True)
            results.append((result.language, result.confidence * weight))
        
        # Aggregate results
        lang_scores = {}
        total_weight = sum(weights)
        
        for lang, score in results:
            if lang not in lang_scores:
                lang_scores[lang] = 0
            lang_scores[lang] += score
        
        # Normalize
        if total_weight > 0:
            for lang in lang_scores:
                lang_scores[lang] /= total_weight
        
        # Get top result
        if lang_scores:
            top_lang = max(lang_scores.items(), key=lambda x: x[1])
            
            alternatives = sorted(
                [(lang, conf) for lang, conf in lang_scores.items() if lang != top_lang[0]],
                key=lambda x: x[1],
                reverse=True
            )[:3]
            
            return LanguageDetectionResult(
                language=top_lang[0],
                confidence=top_lang[1],
                method="audio_aggregate",
                alternatives=alternatives
            )
        
        return LanguageDetectionResult(
            language="en",
            confidence=0.3,
            method="default",
            alternatives=[]
        )
    
    def clear_cache(self):
        """Clear detection cache"""
        self.detection_cache.clear()
        logger.info("Detection cache cleared")
    
    def get_statistics(self) -> Dict:
        """
        Get detector statistics.
        
        Returns:
            Statistics dictionary
        """
        return {
            "detectors_available": list(self.detectors.keys()),
            "num_detectors": len(self.detectors),
            "cache_size": len(self.detection_cache),
            "cache_max_size": self.cache_max_size
        }


# Global detector instance
_language_detector: Optional[LanguageDetector] = None


def get_language_detector() -> LanguageDetector:
    """Get or create global language detector"""
    global _language_detector
    
    if _language_detector is None:
        _language_detector = LanguageDetector()
    
    return _language_detector


def test_language_detector():
    """Test language detector functionality"""
    print("Testing Language Detector...")
    
    detector = LanguageDetector()
    
    print(f"✅ Detector initialized with {len(detector.detectors)} backends")
    print(f"   Available: {list(detector.detectors.keys())}")
    
    # Test detection
    test_texts = {
        "Hello, how are you today? I hope you're doing well.": "en",
        "Hola, ¿cómo estás hoy? Espero que estés bien.": "es",
        "Bonjour, comment allez-vous aujourd'hui? J'espère que vous allez bien.": "fr",
        "Hallo, wie geht es dir heute? Ich hoffe, es geht dir gut.": "de",
        "नमस्ते, आज आप कैसे हैं? मुझे आशा है कि आप ठीक हैं।": "hi",
        "Привет, как дела сегодня? Надеюсь, у тебя всё хорошо.": "ru",
        "こんにちは、今日はお元気ですか？元気でいることを願っています。": "ja",
        "你好，你今天好吗？我希望你一切都好。": "zh"
    }
    
    print("\n🔍 Single Detection Tests:")
    for text, expected in test_texts.items():
        result = detector.detect(text, ensemble=False)
        status = "✅" if result.language == expected else "⚠️"
        print(f"   {status} '{text[:40]}...'")
        print(f"      Detected: {result.language} ({result.confidence:.2f}) via {result.method}")
    
    print("\n🎯 Ensemble Detection Tests:")
    for text, expected in test_texts.items():
        result = detector.detect(text, ensemble=True)
        status = "✅" if result.language == expected else "⚠️"
        print(f"   {status} '{text[:40]}...'")
        print(f"      Detected: {result.language} ({result.confidence:.2f}) via {result.method}")
        if result.alternatives:
            alts = ", ".join([f"{lang}({conf:.2f})" for lang, conf in result.alternatives])
            print(f"      Alternatives: {alts}")
    
    # Test audio aggregation
    print("\n🎤 Audio Transcription Aggregation:")
    transcriptions = [
        "Hello, how are you?",
        "I am fine, thank you.",
        "What can I do for you today?"
    ]
    result = detector.detect_from_audio_text(transcriptions)
    print(f"   Detected: {result.language} ({result.confidence:.2f})")
    
    # Statistics
    print("\n📊 Statistics:")
    stats = detector.get_statistics()
    for key, value in stats.items():
        print(f"   {key}: {value}")
    
    print("\n✨ Language Detector test complete!")


if __name__ == "__main__":
    test_language_detector()
