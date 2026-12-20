"""
RAG (Retrieval-Augmented Generation) System
Provides document ingestion, vector storage, and semantic search
"""

from .chroma_client import ChromaDBClient, get_chroma_client
from .document_processor import DocumentProcessor
from .text_preprocessor import TextPreprocessor, create_preprocessor
from .retriever import DocumentRetriever, create_retriever

try:
    from .embeddings import EmbeddingGenerator, get_embedding_generator
    _has_embeddings = True
except ImportError:
    EmbeddingGenerator = None
    get_embedding_generator = None
    _has_embeddings = False

__all__ = [
    "ChromaDBClient",
    "get_chroma_client",
    "DocumentProcessor",
    "TextPreprocessor",
    "create_preprocessor",
    "EmbeddingGenerator",
    "get_embedding_generator",
    "DocumentRetriever",
    "create_retriever"
]
