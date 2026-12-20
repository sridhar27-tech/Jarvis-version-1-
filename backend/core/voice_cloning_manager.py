"""
Voice Cloning Manager for JARVIS v2.0

Enhanced voice cloning with profile management, storage, and reuse.
Allows users to create, store, and manage custom cloned voices.

Features:
- Voice profile creation from reference audio
- Voice profile storage and management
- Voice quality analysis
- Multi-sample voice training
- Voice profile metadata (name, description, tags)
- Voice preview generation
"""

import logging
import os
import json
import hashlib
import shutil
from pathlib import Path
from typing import Optional, List, Dict, Tuple
from datetime import datetime
import tempfile

logger = logging.getLogger(__name__)


class VoiceProfile:
    """Represents a cloned voice profile"""
    
    def __init__(
        self,
        profile_id: str,
        name: str,
        description: str = "",
        reference_audio_path: str = "",
        created_at: str = "",
        tags: List[str] = None,
        quality_score: float = 0.0,
        language: str = "en",
        metadata: Dict = None
    ):
        self.profile_id = profile_id
        self.name = name
        self.description = description
        self.reference_audio_path = reference_audio_path
        self.created_at = created_at or datetime.now().isoformat()
        self.tags = tags or []
        self.quality_score = quality_score
        self.language = language
        self.metadata = metadata or {}
    
    def to_dict(self) -> Dict:
        """Convert profile to dictionary"""
        return {
            "profile_id": self.profile_id,
            "name": self.name,
            "description": self.description,
            "reference_audio_path": self.reference_audio_path,
            "created_at": self.created_at,
            "tags": self.tags,
            "quality_score": self.quality_score,
            "language": self.language,
            "metadata": self.metadata
        }
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'VoiceProfile':
        """Create profile from dictionary"""
        return cls(**data)


class VoiceCloningManager:
    """
    Manager for voice cloning profiles and operations.
    """
    
    def __init__(self, storage_dir: str = None):
        """
        Initialize voice cloning manager.
        
        Args:
            storage_dir: Directory to store voice profiles
        """
        if storage_dir is None:
            storage_dir = os.path.join(
                os.path.dirname(__file__),
                "..", "..", "data", "voice_profiles"
            )
        
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        
        # Subdirectories
        self.profiles_dir = self.storage_dir / "profiles"
        self.profiles_dir.mkdir(exist_ok=True)
        
        self.audio_dir = self.storage_dir / "audio"
        self.audio_dir.mkdir(exist_ok=True)
        
        self.samples_dir = self.storage_dir / "samples"
        self.samples_dir.mkdir(exist_ok=True)
        
        # Profile index file
        self.index_file = self.storage_dir / "profiles_index.json"
        self._load_index()
        
        logger.info(f"Voice cloning manager initialized at: {self.storage_dir}")
    
    def _load_index(self):
        """Load profiles index from disk"""
        if self.index_file.exists():
            try:
                with open(self.index_file, 'r') as f:
                    self.profiles_index = json.load(f)
            except Exception as e:
                logger.error(f"Failed to load profiles index: {e}")
                self.profiles_index = {}
        else:
            self.profiles_index = {}
    
    def _save_index(self):
        """Save profiles index to disk"""
        try:
            with open(self.index_file, 'w') as f:
                json.dump(self.profiles_index, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save profiles index: {e}")
    
    def _generate_profile_id(self, name: str, audio_data: bytes) -> str:
        """Generate unique profile ID from name and audio"""
        content = f"{name}:{len(audio_data)}:{datetime.now().isoformat()}"
        return hashlib.md5(content.encode()).hexdigest()[:16]
    
    def create_profile(
        self,
        name: str,
        reference_audio: str,
        description: str = "",
        tags: List[str] = None,
        language: str = "en"
    ) -> VoiceProfile:
        """
        Create a new voice profile from reference audio.
        
        Args:
            name: Profile name
            reference_audio: Path to reference audio file
            description: Profile description
            tags: Profile tags for categorization
            language: Voice language
            
        Returns:
            VoiceProfile object
        """
        try:
            # Read audio file
            with open(reference_audio, 'rb') as f:
                audio_data = f.read()
            
            # Generate profile ID
            profile_id = self._generate_profile_id(name, audio_data)
            
            # Check if profile already exists
            if profile_id in self.profiles_index:
                logger.warning(f"Profile {profile_id} already exists")
                return self.get_profile(profile_id)
            
            # Save reference audio
            audio_ext = os.path.splitext(reference_audio)[1]
            audio_filename = f"{profile_id}{audio_ext}"
            audio_path = self.audio_dir / audio_filename
            
            shutil.copy2(reference_audio, audio_path)
            
            # Analyze audio quality
            quality_score = self._analyze_audio_quality(str(audio_path))
            
            # Create profile
            profile = VoiceProfile(
                profile_id=profile_id,
                name=name,
                description=description,
                reference_audio_path=str(audio_path),
                tags=tags or [],
                quality_score=quality_score,
                language=language,
                metadata={
                    "audio_size": len(audio_data),
                    "audio_format": audio_ext[1:],
                    "created_by": "jarvis_v2"
                }
            )
            
            # Save profile
            self._save_profile(profile)
            
            # Update index
            self.profiles_index[profile_id] = {
                "name": name,
                "created_at": profile.created_at,
                "language": language,
                "quality_score": quality_score
            }
            self._save_index()
            
            logger.info(f"Created voice profile: {profile_id} ({name})")
            return profile
            
        except Exception as e:
            logger.error(f"Failed to create voice profile: {e}")
            raise
    
    def _save_profile(self, profile: VoiceProfile):
        """Save profile to disk"""
        profile_file = self.profiles_dir / f"{profile.profile_id}.json"
        
        try:
            with open(profile_file, 'w') as f:
                json.dump(profile.to_dict(), f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save profile: {e}")
            raise
    
    def get_profile(self, profile_id: str) -> Optional[VoiceProfile]:
        """
        Get voice profile by ID.
        
        Args:
            profile_id: Profile identifier
            
        Returns:
            VoiceProfile object or None
        """
        profile_file = self.profiles_dir / f"{profile_id}.json"
        
        if not profile_file.exists():
            logger.warning(f"Profile not found: {profile_id}")
            return None
        
        try:
            with open(profile_file, 'r') as f:
                data = json.load(f)
            
            return VoiceProfile.from_dict(data)
            
        except Exception as e:
            logger.error(f"Failed to load profile: {e}")
            return None
    
    def list_profiles(
        self,
        language: Optional[str] = None,
        tags: Optional[List[str]] = None,
        min_quality: float = 0.0
    ) -> List[VoiceProfile]:
        """
        List all voice profiles with optional filters.
        
        Args:
            language: Filter by language
            tags: Filter by tags (any match)
            min_quality: Minimum quality score
            
        Returns:
            List of VoiceProfile objects
        """
        profiles = []
        
        for profile_id in self.profiles_index.keys():
            profile = self.get_profile(profile_id)
            
            if not profile:
                continue
            
            # Apply filters
            if language and profile.language != language:
                continue
            
            if tags and not any(tag in profile.tags for tag in tags):
                continue
            
            if profile.quality_score < min_quality:
                continue
            
            profiles.append(profile)
        
        # Sort by quality score (descending)
        profiles.sort(key=lambda p: p.quality_score, reverse=True)
        
        return profiles
    
    def update_profile(
        self,
        profile_id: str,
        name: Optional[str] = None,
        description: Optional[str] = None,
        tags: Optional[List[str]] = None
    ) -> bool:
        """
        Update profile metadata.
        
        Args:
            profile_id: Profile identifier
            name: New name (optional)
            description: New description (optional)
            tags: New tags (optional)
            
        Returns:
            True if updated successfully
        """
        profile = self.get_profile(profile_id)
        
        if not profile:
            return False
        
        try:
            # Update fields
            if name:
                profile.name = name
            if description is not None:
                profile.description = description
            if tags is not None:
                profile.tags = tags
            
            # Save profile
            self._save_profile(profile)
            
            # Update index
            if name:
                self.profiles_index[profile_id]["name"] = name
                self._save_index()
            
            logger.info(f"Updated profile: {profile_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to update profile: {e}")
            return False
    
    def delete_profile(self, profile_id: str) -> bool:
        """
        Delete voice profile.
        
        Args:
            profile_id: Profile identifier
            
        Returns:
            True if deleted successfully
        """
        profile = self.get_profile(profile_id)
        
        if not profile:
            return False
        
        try:
            # Delete profile file
            profile_file = self.profiles_dir / f"{profile_id}.json"
            if profile_file.exists():
                profile_file.unlink()
            
            # Delete reference audio
            if profile.reference_audio_path and os.path.exists(profile.reference_audio_path):
                os.unlink(profile.reference_audio_path)
            
            # Delete from index
            if profile_id in self.profiles_index:
                del self.profiles_index[profile_id]
                self._save_index()
            
            logger.info(f"Deleted profile: {profile_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to delete profile: {e}")
            return False
    
    def clone_with_profile(
        self,
        profile_id: str,
        text: str,
        output_path: Optional[str] = None,
        tts_engine = None
    ) -> Optional[str]:
        """
        Clone voice using stored profile.
        
        Args:
            profile_id: Profile identifier
            text: Text to synthesize
            output_path: Output audio path (optional)
            tts_engine: TTS engine instance (optional)
            
        Returns:
            Path to generated audio or None
        """
        profile = self.get_profile(profile_id)
        
        if not profile:
            logger.error(f"Profile not found: {profile_id}")
            return None
        
        try:
            # Create TTS engine if not provided
            if tts_engine is None:
                from .coqui_tts import create_coqui_tts
                tts_engine = create_coqui_tts(language=profile.language)
            
            if not tts_engine:
                raise RuntimeError("Failed to create TTS engine")
            
            # Clone voice
            output = tts_engine.clone_voice(
                text=text,
                reference_audio=profile.reference_audio_path,
                output_path=output_path
            )
            
            logger.info(f"Cloned voice with profile: {profile_id}")
            return output
            
        except Exception as e:
            logger.error(f"Voice cloning failed: {e}")
            return None
    
    def generate_sample(
        self,
        profile_id: str,
        sample_text: str = "Hello, this is a voice sample.",
        tts_engine = None
    ) -> Optional[str]:
        """
        Generate sample audio for profile preview.
        
        Args:
            profile_id: Profile identifier
            sample_text: Sample text to synthesize
            tts_engine: TTS engine instance (optional)
            
        Returns:
            Path to sample audio or None
        """
        # Create sample path
        sample_path = self.samples_dir / f"{profile_id}_sample.wav"
        
        # Clone voice
        output = self.clone_with_profile(
            profile_id=profile_id,
            text=sample_text,
            output_path=str(sample_path),
            tts_engine=tts_engine
        )
        
        if output:
            logger.info(f"Generated sample for profile: {profile_id}")
        
        return output
    
    def _analyze_audio_quality(self, audio_path: str) -> float:
        """
        Analyze audio quality and return score 0-1.
        
        Args:
            audio_path: Path to audio file
            
        Returns:
            Quality score (0.0-1.0)
        """
        try:
            import wave
            import numpy as np
            
            with wave.open(audio_path, 'rb') as wav:
                # Get audio properties
                sample_rate = wav.getframerate()
                n_channels = wav.getnchannels()
                n_frames = wav.getnframes()
                duration = n_frames / sample_rate
                
                # Read audio data
                audio_data = wav.readframes(n_frames)
                audio_array = np.frombuffer(audio_data, dtype=np.int16)
                
                # Calculate quality metrics
                score = 0.0
                
                # Duration score (3-10 seconds is optimal)
                if 3 <= duration <= 10:
                    score += 0.3
                elif 2 <= duration <= 15:
                    score += 0.15
                
                # Sample rate score (16kHz+ is good)
                if sample_rate >= 16000:
                    score += 0.3
                elif sample_rate >= 8000:
                    score += 0.15
                
                # Signal level score (not too quiet, not clipping)
                max_amplitude = np.max(np.abs(audio_array))
                normalized_level = max_amplitude / 32768.0
                
                if 0.3 <= normalized_level <= 0.9:
                    score += 0.2
                elif 0.1 <= normalized_level <= 1.0:
                    score += 0.1
                
                # Dynamic range score
                std_dev = np.std(audio_array)
                if std_dev > 1000:
                    score += 0.2
                elif std_dev > 500:
                    score += 0.1
                
                return min(score, 1.0)
                
        except Exception as e:
            logger.warning(f"Audio quality analysis failed: {e}")
            return 0.5  # Default medium quality
    
    def get_statistics(self) -> Dict:
        """
        Get voice cloning statistics.
        
        Returns:
            Statistics dictionary
        """
        profiles = self.list_profiles()
        
        languages = {}
        total_quality = 0.0
        
        for profile in profiles:
            # Count by language
            if profile.language not in languages:
                languages[profile.language] = 0
            languages[profile.language] += 1
            
            # Sum quality
            total_quality += profile.quality_score
        
        avg_quality = total_quality / len(profiles) if profiles else 0.0
        
        # Get storage size
        storage_size = sum(
            f.stat().st_size for f in self.storage_dir.rglob('*') if f.is_file()
        )
        
        return {
            "total_profiles": len(profiles),
            "languages": languages,
            "average_quality": round(avg_quality, 2),
            "storage_size_mb": round(storage_size / (1024 * 1024), 2),
            "storage_path": str(self.storage_dir)
        }


# Global manager instance
_voice_cloning_manager: Optional[VoiceCloningManager] = None


def get_voice_cloning_manager() -> VoiceCloningManager:
    """Get or create global voice cloning manager"""
    global _voice_cloning_manager
    
    if _voice_cloning_manager is None:
        _voice_cloning_manager = VoiceCloningManager()
    
    return _voice_cloning_manager


# Test function
def test_voice_cloning_manager():
    """Test voice cloning manager functionality"""
    print("Testing Voice Cloning Manager...")
    
    manager = VoiceCloningManager()
    
    print(f"✅ Manager initialized at: {manager.storage_dir}")
    
    # Get statistics
    stats = manager.get_statistics()
    print(f"\n📊 Statistics:")
    print(f"   Total profiles: {stats['total_profiles']}")
    print(f"   Storage size: {stats['storage_size_mb']} MB")
    
    print("\n✨ Voice Cloning Manager test complete!")


if __name__ == "__main__":
    test_voice_cloning_manager()
