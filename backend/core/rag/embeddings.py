"""
Embedding Generation
Handles text embedding generation for vector search
Supports multiple embedding models with caching and batch processing
"""

import logging
from typing import List, Union, Optional, Dict, Any
from pathlib import Path
import hashlib
import pickle
from functools import lru_cache

try:
    from sentence_transformers import SentenceTransformer
    _has_sentence_transformers = True
except ImportError:
    SentenceTransformer = None
    _has_sentence_transformers = False

from .config import rag_config

logger = logging.getLogger(__name__)


class EmbeddingGenerator:
    """
    Generates embeddings for text using sentence transformers
    Supports multiple models, batch processing, and caching
    """
    
    # Supported embedding models with their dimensions
    SUPPORTED_MODELS = {
        "all-MiniLM-L6-v2": 384,  # Fast, good quality
        "all-mpnet-base-v2": 768,  # Better quality, slower
        "paraphrase-multilingual-MiniLM-L12-v2": 384,  # Multilingual
        "all-distilroberta-v1": 768,  # High quality
    }
    
    def __init__(
        self, 
        model_name: Optional[str] = None,
        cache_dir: Optional[str] = None,
        use_cache: bool = True,
        device: Optional[str] = None,
        batch_size: int = 32
    ):
        """
        Initialize embedding generator
        
        Args:
            model_name: Name of sentence transformer model
            cache_dir: Directory for caching embeddings
            use_cache: Whether to cache embeddings
            device: Device to use ('cuda', 'cpu', or None for auto)
            batch_size: Batch size for processing multiple texts
        """
        if not _has_sentence_transformers:
            raise ImportError(
                "sentence-transformers is required for embeddings. "
                "Install with: pip install sentence-transformers"
            )
        
        self.model_name = model_name or rag_config.embedding_model
        self.cache_dir = Path(cache_dir) if cache_dir else Path.home() / ".jarvis" / "embedding_cache"
        self.use_cache = use_cache
        self.device = device
        self.batch_size = batch_size
        self.model = None
        self._embedding_dim = None
        
        # Create cache directory
        if self.use_cache:
            self.cache_dir.mkdir(parents=True, exist_ok=True)
        
        self._load_model()
    
    def _load_model(self):
        """Load the sentence transformer model"""
        try:
            logger.info(f"Loading embedding model: {self.model_name}")
            
            # Load model with optional device specification
            if self.device:
                self.model = SentenceTransformer(self.model_name, device=self.device)
            else:
                self.model = SentenceTransformer(self.model_name)
            
            self._embedding_dim = self.model.get_sentence_embedding_dimension()
            
            logger.info(
                f"Embedding model loaded successfully "
                f"(dimension: {self._embedding_dim}, device: {self.model.device})"
            )
        except Exception as e:
            logger.error(f"Failed to load embedding model: {e}")
            raise
    
    def _get_cache_key(self, text: str) -> str:
        """
        Generate cache key for text
        
        Args:
            text: Input text
            
        Returns:
            str: Cache key (hash)
        """
        # Include model name in hash to avoid conflicts between models
        cache_string = f"{self.model_name}:{text}"
        return hashlib.sha256(cache_string.encode()).hexdigest()
    
    def _load_from_cache(self, cache_key: str) -> Optional[List[float]]:
        """
        Load embedding from cache
        
        Args:
            cache_key: Cache key
            
        Returns:
            Optional[List[float]]: Cached embedding or None
        """
        if not self.use_cache:
            return None
        
        cache_file = self.cache_dir / f"{cache_key}.pkl"
        
        if cache_file.exists():
            try:
                with open(cache_file, 'rb') as f:
                    return pickle.load(f)
            except Exception as e:
                logger.warning(f"Failed to load from cache: {e}")
                return None
        
        return None
    
    def _save_to_cache(self, cache_key: str, embedding: List[float]):
        """
        Save embedding to cache
        
        Args:
            cache_key: Cache key
            embedding: Embedding to cache
        """
        if not self.use_cache:
            return
        
        cache_file = self.cache_dir / f"{cache_key}.pkl"
        
        try:
            with open(cache_file, 'wb') as f:
                pickle.dump(embedding, f)
        except Exception as e:
            logger.warning(f"Failed to save to cache: {e}")
    
    def generate_embedding(self, text: str, use_cache: Optional[bool] = None) -> List[float]:
        """
        Generate embedding for a single text
        
        Args:
            text: Input text
            use_cache: Override instance cache setting
            
        Returns:
            List[float]: Embedding vector
        """
        if not text or not text.strip():
            # Return zero vector for empty text
            return [0.0] * self._embedding_dim
        
        use_cache = use_cache if use_cache is not None else self.use_cache
        
        # Try to load from cache
        if use_cache:
            cache_key = self._get_cache_key(text)
            cached = self._load_from_cache(cache_key)
            if cached is not None:
                logger.debug(f"Loaded embedding from cache")
                return cached
        
        try:
            # Generate embedding
            embedding = self.model.encode(
                text, 
                convert_to_numpy=True,
                show_progress_bar=False
            )
            embedding_list = embedding.tolist()
            
            # Save to cache
            if use_cache:
                self._save_to_cache(cache_key, embedding_list)
            
            return embedding_list
            
        except Exception as e:
            logger.error(f"Error generating embedding: {e}")
            raise
    
    def generate_embeddings(
        self, 
        texts: List[str], 
        use_cache: Optional[bool] = None,
        show_progress: bool = False
    ) -> List[List[float]]:
        """
        Generate embeddings for multiple texts with batch processing
        
        Args:
            texts: List of input texts
            use_cache: Override instance cache setting
            show_progress: Show progress bar
            
        Returns:
            List[List[float]]: List of embedding vectors
        """
        if not texts:
            return []
        
        use_cache = use_cache if use_cache is not None else self.use_cache
        
        embeddings = []
        texts_to_process = []
        text_indices = []
        
        # Check cache for each text
        for idx, text in enumerate(texts):
            if not text or not text.strip():
                # Zero vector for empty text
                embeddings.append([0.0] * self._embedding_dim)
                continue
            
            if use_cache:
                cache_key = self._get_cache_key(text)
                cached = self._load_from_cache(cache_key)
                if cached is not None:
                    embeddings.append(cached)
                    continue
            
            # Need to generate this embedding
            embeddings.append(None)  # Placeholder
            texts_to_process.append(text)
            text_indices.append(idx)
        
        # Generate embeddings for uncached texts
        if texts_to_process:
            logger.info(f"Generating {len(texts_to_process)} embeddings (batch size: {self.batch_size})")
            
            try:
                # Process in batches
                generated = self.model.encode(
                    texts_to_process,
                    batch_size=self.batch_size,
                    convert_to_numpy=True,
                    show_progress_bar=show_progress
                )
                
                # Convert to lists and cache
                for idx, (text, embedding) in enumerate(zip(texts_to_process, generated)):
                    embedding_list = embedding.tolist()
                    
                    # Save to cache
                    if use_cache:
                        cache_key = self._get_cache_key(text)
                        self._save_to_cache(cache_key, embedding_list)
                    
                    # Insert into results at correct position
                    result_idx = text_indices[idx]
                    embeddings[result_idx] = embedding_list
                
            except Exception as e:
                logger.error(f"Error generating embeddings: {e}")
                raise
        
        return embeddings
    
    def get_embedding_dimension(self) -> int:
        """
        Get the dimension of embeddings produced by this model
        
        Returns:
            int: Embedding dimension
        """
        return self._embedding_dim
    
    def get_model_info(self) -> Dict[str, Any]:
        """
        Get information about the embedding model
        
        Returns:
            Dict: Model information
        """
        return {
            "model_name": self.model_name,
            "max_seq_length": self.model.max_seq_length if self.model else None,
            "embedding_dimension": self._embedding_dim,
            "device": str(self.model.device) if self.model else None,
            "batch_size": self.batch_size,
            "cache_enabled": self.use_cache,
            "cache_dir": str(self.cache_dir) if self.use_cache else None,
        }
    
    def clear_cache(self) -> int:
        """
        Clear the embedding cache
        
        Returns:
            int: Number of files deleted
        """
        if not self.use_cache or not self.cache_dir.exists():
            return 0
        
        deleted = 0
        for cache_file in self.cache_dir.glob("*.pkl"):
            try:
                cache_file.unlink()
                deleted += 1
            except Exception as e:
                logger.warning(f"Failed to delete cache file {cache_file}: {e}")
        
        logger.info(f"Cleared {deleted} cached embeddings")
        return deleted
    
    def compute_similarity(self, embedding1: List[float], embedding2: List[float]) -> float:
        """
        Compute cosine similarity between two embeddings
        
        Args:
            embedding1: First embedding
            embedding2: Second embedding
            
        Returns:
            float: Cosine similarity (-1 to 1)
        """
        import numpy as np
        
        emb1 = np.array(embedding1)
        emb2 = np.array(embedding2)
        
        # Cosine similarity
        dot_product = np.dot(emb1, emb2)
        norm1 = np.linalg.norm(emb1)
        norm2 = np.linalg.norm(emb2)
        
        if norm1 == 0 or norm2 == 0:
            return 0.0
        
        return dot_product / (norm1 * norm2)
    
    @staticmethod
    def list_supported_models() -> List[str]:
        """
        List all supported embedding models
        
        Returns:
            List[str]: Model names
        """
        return list(EmbeddingGenerator.SUPPORTED_MODELS.keys())


# Global embedding generator instance
_embedding_generator: Optional[EmbeddingGenerator] = None


def get_embedding_generator() -> EmbeddingGenerator:
    """
    Get or create global embedding generator instance
    
    Returns:
        EmbeddingGenerator: Global generator instance
    """
    global _embedding_generator
    
    if _embedding_generator is None:
        _embedding_generator = EmbeddingGenerator()
    
    return _embedding_generator
