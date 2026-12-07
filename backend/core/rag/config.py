"""
RAG System Configuration
Settings and constants for the RAG system
"""

import os
from dataclasses import dataclass
from typing import List


@dataclass
class RAGConfig:
    """Configuration for RAG system"""
    
    # ChromaDB settings
    chroma_persist_dir: str = os.getenv("CHROMADB_PERSIST_DIR", "./data/chromadb")
    chroma_host: str = os.getenv("CHROMADB_HOST", None)
    chroma_port: int = int(os.getenv("CHROMADB_PORT", "8001")) if os.getenv("CHROMADB_PORT") else None
    
    # Embedding model settings
    embedding_model: str = "all-MiniLM-L6-v2"  # Fast and efficient
    # Alternative models:
    # - "all-mpnet-base-v2"  # Better quality, slower
    # - "paraphrase-multilingual-MiniLM-L12-v2"  # Multilingual support
    
    # Collection settings
    default_collection: str = "jarvis_documents"
    
    # Document processing settings
    chunk_size: int = 1000  # Characters per chunk
    chunk_overlap: int = 200  # Overlap between chunks
    
    # Retrieval settings
    default_k: int = 5  # Number of documents to retrieve
    max_k: int = 20  # Maximum number of documents
    similarity_threshold: float = 0.7  # Minimum similarity score
    
    # Supported file types
    supported_extensions: List[str] = None
    
    def __post_init__(self):
        """Initialize default values"""
        if self.supported_extensions is None:
            self.supported_extensions = [
                ".txt", ".md", ".pdf", ".docx", ".doc",
                ".py", ".js", ".java", ".cpp", ".c",
                ".html", ".css", ".json", ".xml", ".csv"
            ]
    
    @property
    def use_server_mode(self) -> bool:
        """Check if using ChromaDB server mode"""
        return self.chroma_host is not None and self.chroma_port is not None


# Global configuration instance
rag_config = RAGConfig()
