"""
ChromaDB Client
Manages vector database connection and operations
"""

import os
import logging
from typing import List, Dict, Any, Optional
import chromadb
from chromadb.config import Settings
from chromadb.utils import embedding_functions

logger = logging.getLogger(__name__)


class ChromaDBClient:
    """
    Manages ChromaDB vector database for RAG system
    """
    
    def __init__(
        self,
        persist_directory: str = "./data/chromadb",
        host: Optional[str] = None,
        port: Optional[int] = None
    ):
        """
        Initialize ChromaDB client
        
        Args:
            persist_directory: Local directory to persist database
            host: Optional ChromaDB server host
            port: Optional ChromaDB server port
        """
        self.persist_directory = persist_directory
        self.host = host or os.getenv("CHROMADB_HOST")
        self.port = port or os.getenv("CHROMADB_PORT")
        
        # Initialize client
        self.client = self._initialize_client()
        
        # Default collection for documents
        self.default_collection_name = "jarvis_documents"
        
        logger.info("ChromaDB client initialized successfully")
    
    def _initialize_client(self) -> chromadb.Client:
        """
        Initialize ChromaDB client based on configuration
        
        Returns:
            chromadb.Client: Initialized client
        """
        try:
            # Use HTTP client if host/port specified
            if self.host and self.port:
                logger.info(f"Connecting to ChromaDB server at {self.host}:{self.port}")
                return chromadb.HttpClient(
                    host=self.host,
                    port=int(self.port)
                )
            
            # Use persistent client for local storage
            logger.info(f"Using local ChromaDB at {self.persist_directory}")
            
            # Create directory if it doesn't exist
            os.makedirs(self.persist_directory, exist_ok=True)
            
            return chromadb.PersistentClient(
                path=self.persist_directory,
                settings=Settings(
                    anonymized_telemetry=False,
                    allow_reset=True
                )
            )
            
        except Exception as e:
            logger.error(f"Failed to initialize ChromaDB client: {e}")
            raise
    
    def create_collection(
        self,
        name: str,
        embedding_function: Optional[Any] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> chromadb.Collection:
        """
        Create a new collection
        
        Args:
            name: Collection name
            embedding_function: Optional custom embedding function
            metadata: Optional collection metadata
            
        Returns:
            chromadb.Collection: Created collection
        """
        try:
            # Use default embedding function if none provided
            if embedding_function is None:
                embedding_function = embedding_functions.SentenceTransformerEmbeddingFunction(
                    model_name="all-MiniLM-L6-v2"
                )
            
            collection = self.client.create_collection(
                name=name,
                embedding_function=embedding_function,
                metadata=metadata or {}
            )
            
            logger.info(f"Created collection: {name}")
            return collection
            
        except Exception as e:
            logger.error(f"Error creating collection {name}: {e}")
            raise
    
    def get_or_create_collection(
        self,
        name: str,
        embedding_function: Optional[Any] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> chromadb.Collection:
        """
        Get existing collection or create if doesn't exist
        
        Args:
            name: Collection name
            embedding_function: Optional custom embedding function
            metadata: Optional collection metadata
            
        Returns:
            chromadb.Collection: Collection object
        """
        try:
            # Use default embedding function if none provided
            if embedding_function is None:
                embedding_function = embedding_functions.SentenceTransformerEmbeddingFunction(
                    model_name="all-MiniLM-L6-v2"
                )
            
            collection = self.client.get_or_create_collection(
                name=name,
                embedding_function=embedding_function,
                metadata=metadata or {}
            )
            
            logger.info(f"Got/created collection: {name}")
            return collection
            
        except Exception as e:
            logger.error(f"Error getting/creating collection {name}: {e}")
            raise
    
    def get_collection(self, name: str) -> chromadb.Collection:
        """
        Get an existing collection
        
        Args:
            name: Collection name
            
        Returns:
            chromadb.Collection: Collection object
        """
        try:
            collection = self.client.get_collection(name=name)
            logger.info(f"Retrieved collection: {name}")
            return collection
            
        except Exception as e:
            logger.error(f"Error getting collection {name}: {e}")
            raise
    
    def delete_collection(self, name: str) -> bool:
        """
        Delete a collection
        
        Args:
            name: Collection name
            
        Returns:
            bool: Success status
        """
        try:
            self.client.delete_collection(name=name)
            logger.info(f"Deleted collection: {name}")
            return True
            
        except Exception as e:
            logger.error(f"Error deleting collection {name}: {e}")
            return False
    
    def list_collections(self) -> List[str]:
        """
        List all collection names
        
        Returns:
            List[str]: Collection names
        """
        try:
            collections = self.client.list_collections()
            collection_names = [c.name for c in collections]
            logger.info(f"Found {len(collection_names)} collections")
            return collection_names
            
        except Exception as e:
            logger.error(f"Error listing collections: {e}")
            return []
    
    def add_documents(
        self,
        collection_name: str,
        documents: List[str],
        metadatas: Optional[List[Dict[str, Any]]] = None,
        ids: Optional[List[str]] = None
    ) -> bool:
        """
        Add documents to a collection
        
        Args:
            collection_name: Name of collection
            documents: List of document texts
            metadatas: Optional list of metadata dicts
            ids: Optional list of document IDs
            
        Returns:
            bool: Success status
        """
        try:
            collection = self.get_or_create_collection(collection_name)
            
            # Generate IDs if not provided
            if ids is None:
                import uuid
                ids = [str(uuid.uuid4()) for _ in documents]
            
            # Add documents
            collection.add(
                documents=documents,
                metadatas=metadatas,
                ids=ids
            )
            
            logger.info(f"Added {len(documents)} documents to {collection_name}")
            return True
            
        except Exception as e:
            logger.error(f"Error adding documents to {collection_name}: {e}")
            return False
    
    def query_documents(
        self,
        collection_name: str,
        query_texts: List[str],
        n_results: int = 10,
        where: Optional[Dict[str, Any]] = None,
        where_document: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Query documents from a collection
        
        Args:
            collection_name: Name of collection
            query_texts: List of query strings
            n_results: Number of results to return per query
            where: Optional metadata filter
            where_document: Optional document content filter
            
        Returns:
            Dict: Query results with ids, documents, distances, metadatas
        """
        try:
            collection = self.get_collection(collection_name)
            
            results = collection.query(
                query_texts=query_texts,
                n_results=n_results,
                where=where,
                where_document=where_document
            )
            
            logger.info(f"Queried {collection_name} with {len(query_texts)} queries")
            return results
            
        except Exception as e:
            logger.error(f"Error querying {collection_name}: {e}")
            return {"ids": [], "documents": [], "distances": [], "metadatas": []}
    
    def delete_documents(
        self,
        collection_name: str,
        ids: List[str]
    ) -> bool:
        """
        Delete documents from a collection
        
        Args:
            collection_name: Name of collection
            ids: List of document IDs to delete
            
        Returns:
            bool: Success status
        """
        try:
            collection = self.get_collection(collection_name)
            collection.delete(ids=ids)
            
            logger.info(f"Deleted {len(ids)} documents from {collection_name}")
            return True
            
        except Exception as e:
            logger.error(f"Error deleting documents from {collection_name}: {e}")
            return False
    
    def get_collection_stats(self, collection_name: str) -> Dict[str, Any]:
        """
        Get statistics about a collection
        
        Args:
            collection_name: Name of collection
            
        Returns:
            Dict: Collection statistics
        """
        try:
            collection = self.get_collection(collection_name)
            count = collection.count()
            
            return {
                "name": collection_name,
                "count": count,
                "metadata": collection.metadata
            }
            
        except Exception as e:
            logger.error(f"Error getting stats for {collection_name}: {e}")
            return {
                "name": collection_name,
                "count": 0,
                "metadata": {},
                "error": str(e)
            }
    
    def reset_database(self) -> bool:
        """
        Reset entire database (use with caution!)
        
        Returns:
            bool: Success status
        """
        try:
            self.client.reset()
            logger.warning("ChromaDB database has been reset")
            return True
            
        except Exception as e:
            logger.error(f"Error resetting database: {e}")
            return False
    
    def health_check(self) -> Dict[str, Any]:
        """
        Check database health
        
        Returns:
            Dict: Health status information
        """
        try:
            # Try to list collections as a health check
            collections = self.list_collections()
            
            return {
                "status": "healthy",
                "collections_count": len(collections),
                "persist_directory": self.persist_directory,
                "mode": "server" if self.host else "local"
            }
            
        except Exception as e:
            return {
                "status": "unhealthy",
                "error": str(e),
                "persist_directory": self.persist_directory,
                "mode": "server" if self.host else "local"
            }


# Global client instance
_chroma_client: Optional[ChromaDBClient] = None


def get_chroma_client() -> ChromaDBClient:
    """
    Get or create global ChromaDB client instance
    
    Returns:
        ChromaDBClient: Global client instance
    """
    global _chroma_client
    
    if _chroma_client is None:
        persist_dir = os.getenv("CHROMADB_PERSIST_DIR", "./data/chromadb")
        _chroma_client = ChromaDBClient(persist_directory=persist_dir)
    
    return _chroma_client
