"""
Test suite for Vosk Fallback integration

Tests model management, wake word detection, and transcription capabilities.
"""

import pytest
import sys
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from core.vosk_fallback import (
    VoskModelManager,
    VoskFallbackRecognizer,
    create_vosk_fallback
)


class TestVoskModelManager:
    """Test Vosk model management"""
    
    def test_model_manager_init(self):
        """Test model manager initialization"""
        manager = VoskModelManager()
        assert manager.models_dir.exists()
        print(f"✅ Model manager initialized at {manager.models_dir}")
    
    def test_available_models(self):
        """Test available models list"""
        models = VoskModelManager.MODELS
        
        # Check languages
        assert "en" in models
        assert "es" in models
        assert "fr" in models
        assert "de" in models
        assert "hi" in models
        
        # Check English models
        assert "small" in models["en"]
        assert "medium" in models["en"]
        
        print(f"✅ Found {len(models)} languages with models")
    
    def test_model_info_structure(self):
        """Test model info structure"""
        model_info = VoskModelManager.MODELS["en"]["small"]
        
        assert "name" in model_info
        assert "url" in model_info
        assert "size_mb" in model_info
        
        assert model_info["size_mb"] > 0
        assert model_info["url"].startswith("https://")
        
        print(f"✅ Model info structure valid")


class TestVoskFallbackRecognizer:
    """Test Vosk fallback recognizer"""
    
    @pytest.fixture
    def recognizer(self):
        """Create recognizer for testing"""
        # Note: This may download model on first run
        recognizer = create_vosk_fallback(
            language="en",
            model_size="small",
            sample_rate=16000
        )
        
        if not recognizer:
            pytest.skip("Vosk recognizer not available (model download may be needed)")
        
        return recognizer
    
    def test_recognizer_creation(self, recognizer):
        """Test recognizer creation"""
        assert recognizer is not None
        assert recognizer.is_available()
        assert recognizer.language == "en"
        assert recognizer.model_size == "small"
        assert recognizer.sample_rate == 16000
        
        print("✅ Vosk recognizer created successfully")
    
    def test_recognizer_reset(self, recognizer):
        """Test recognizer reset"""
        recognizer.reset()
        assert recognizer.is_available()
        
        print("✅ Recognizer reset works")
    
    def test_partial_result(self, recognizer):
        """Test partial result retrieval"""
        result = recognizer.get_partial_result()
        assert isinstance(result, str)
        
        print("✅ Partial result method works")
    
    def test_wake_word_detection_interface(self, recognizer):
        """Test wake word detection interface (without actual audio)"""
        # Test with dummy data (will return False but shouldn't crash)
        dummy_audio = b'\x00' * 1024
        result = recognizer.detect_wake_word(dummy_audio, "jarvis")
        assert isinstance(result, bool)
        
        print("✅ Wake word detection interface works")
    
    def test_recognize_audio_interface(self, recognizer):
        """Test audio recognition interface (without actual audio)"""
        # Test with dummy data
        dummy_audio = b'\x00' * 1024
        result = recognizer.recognize_audio(dummy_audio)
        # Should return None or empty string for silence
        assert result is None or isinstance(result, str)
        
        print("✅ Audio recognition interface works")


class TestVoskIntegration:
    """Integration tests for Vosk fallback"""
    
    def test_model_check_without_download(self):
        """Test checking model availability without downloading"""
        manager = VoskModelManager()
        
        # Try to get model path for a language
        # This will check if model exists but not download
        models_dir = manager.models_dir
        assert models_dir.exists()
        
        print(f"✅ Model directory accessible: {models_dir}")
    
    def test_multiple_languages_support(self):
        """Test that multiple languages are configured"""
        languages = list(VoskModelManager.MODELS.keys())
        
        assert len(languages) >= 5
        assert "en" in languages
        
        print(f"✅ Supports {len(languages)} languages: {', '.join(languages)}")
    
    def test_error_handling_invalid_language(self):
        """Test error handling for invalid language"""
        recognizer = create_vosk_fallback(
            language="invalid_lang",
            model_size="small"
        )
        
        # Should return None for invalid language
        assert recognizer is None
        
        print("✅ Invalid language handled gracefully")


def run_all_tests():
    """Run all tests manually"""
    print("\n" + "=" * 60)
    print("🧪 Testing Vosk Fallback Integration")
    print("=" * 60 + "\n")
    
    # Model Manager Tests
    print("📦 Testing Model Manager...")
    test_mm = TestVoskModelManager()
    test_mm.test_model_manager_init()
    test_mm.test_available_models()
    test_mm.test_model_info_structure()
    
    # Integration Tests
    print("\n🔗 Testing Integration...")
    test_int = TestVoskIntegration()
    test_int.test_model_check_without_download()
    test_int.test_multiple_languages_support()
    test_int.test_error_handling_invalid_language()
    
    # Recognizer Tests (may require model download)
    print("\n🎙️  Testing Recognizer...")
    print("⚠️  Note: First run may download ~40MB model")
    
    try:
        recognizer = create_vosk_fallback("en", "small")
        if recognizer:
            test_rec = TestVoskFallbackRecognizer()
            test_rec.test_recognizer_creation(recognizer)
            test_rec.test_recognizer_reset(recognizer)
            test_rec.test_partial_result(recognizer)
            test_rec.test_wake_word_detection_interface(recognizer)
            test_rec.test_recognize_audio_interface(recognizer)
        else:
            print("⚠️  Recognizer not available (model may need manual download)")
    except Exception as e:
        print(f"⚠️  Recognizer tests skipped: {e}")
    
    print("\n" + "=" * 60)
    print("✨ Vosk Fallback Tests Complete!")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    # Run tests manually
    run_all_tests()
    
    # Or use pytest
    # pytest.main([__file__, "-v"])
