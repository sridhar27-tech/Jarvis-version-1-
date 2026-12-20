"""
Document Retriever
Handles semantic search and document retrieval using vector embeddings
"""

import logging
from typing import List, Dict, Any, Optional, Tuple
from pathlib import Path

from .chroma_client import ChromaDBClient, get_chroma_client
from .embeddings import EmbeddingGenerator, get_embedding_generator
from .document_processor import DocumentProcessor
from .text_preprocessor import TextPreprocessor, create_preprocessor

logger = logging.getLogger(__name__)


class DocumentRetriever:
    """
    Retrieves relevant documents using semantic search
    Integrates document processing, embedding, and vector search
    """
    
    def __init__(
        self,
        collection_name: str = "documents",
        chroma_client: Optional[ChromaDBClient] = None,
        embedding_generator: Optional[EmbeddingGenerator] = None,
        document_processor: Optional[DocumentProcessor] = None,
        text_preprocessor: Optional[TextPreprocessor] = None
    ):
        """
        Initialize document retriever
        
        Args:
            collection_name: Name of ChromaDB collection to use
            chroma_client: ChromaDB client instance (optional)
            embedding_generator: Embedding generator instance (optional)
            document_processor: Document processor instance (optional)
            text_preprocessor: Text preprocessor instance (optional)
        """
        self.collection_name = collection_name
        
        # Initialize or use provided components
        self.chroma_client = chroma_client or get_chroma_client()
        self.embedding_generator = embedding_generator or get_embedding_generator()
        self.document_processor = document_processor or DocumentProcessor()
        self.text_preprocessor = text_preprocessor or create_preprocessor("balanced")
        
        # Get or create collection
        self.collection = self.chroma_client.get_or_create_collection(collection_name)
        
        logger.info(f"DocumentRetriever initialized with collection: {collection_name}")
    
    def ingest_document(
        self,
        file_path: str,
        metadata: Optional[Dict[str, Any]] = None,
        chunk_size: Optional[int] = None,
        overlap: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Ingest a document into the retrieval system
        
        Args:
            file_path: Path to document file
            metadata: Additional metadata for the document
            chunk_size: Chunk size for splitting (optional)
            overlap: Chunk overlap (optional)
            
        Returns:
            Dict: Ingestion statistics
        """
        logger.info(f"Ingesting document: {file_path}")
        
        try:
            # Process document into chunks
            chunks = self.document_processor.process_document(
                file_path,
                chunk_size=chunk_size,
                overlap=overlap,
                metadata=metadata
            )
            
            if not chunks:
                logger.warning(f"No chunks created from {file_path}")
                return {
                    "success": False,
                    "file_path": file_path,
                    "chunks_created": 0,
                    "error": "No text extracted"
                }
            
            # Extract texts and metadata
            texts = [chunk['text'] for chunk in chunks]
            metadatas = [chunk['metadata'] for chunk in chunks]
            
            # Generate embeddings
            logger.info(f"Generating embeddings for {len(texts)} chunks...")
            embeddings = self.embedding_generator.generate_embeddings(texts)
            
            # Generate IDs for chunks
            file_hash = metadatas[0].get('file_hash', '')
            ids = [f"{file_hash}_{i}" for i in range(len(chunks))]
            
            # Add to ChromaDB
            self.chroma_client.add_documents(
                collection_name=self.collection_name,
                documents=texts,
                embeddings=embeddings,
                metadatas=metadatas,
                ids=ids
            )
            
            logger.info(f"Successfully ingested {file_path}: {len(chunks)} chunks added")
            
            return {
                "success": True,
                "file_path": file_path,
                "chunks_created": len(chunks),
                "file_hash": file_hash,
                "ids": ids
            }
            
        except Exception as e:
            logger.error(f"Failed to ingest document {file_path}: {e}")
            return {
                "success": False,
                "file_path": file_path,
                "chunks_created": 0,
                "error": str(e)
            }
    
    def ingest_documents(
        self,
        file_paths: List[str],
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Ingest multiple documents
        
        Args:
            file_paths: List of file paths
            metadata: Common metadata for all documents
            
        Returns:
            Dict: Batch ingestion statistics
        """
        logger.info(f"Batch ingesting {len(file_paths)} documents")
        
        results = []
        total_chunks = 0
        successful = 0
        failed = 0
        
        for file_path in file_paths:
            result = self.ingest_document(file_path, metadata)
            results.append(result)
            
            if result['success']:
                successful += 1
                total_chunks += result['chunks_created']
            else:
                failed += 1
        
        return {
            "total_documents": len(file_paths),
            "successful": successful,
            "failed": failed,
            "total_chunks": total_chunks,
            "results": results
        }
    
    def search(
        self,
        query: str,
        n_results: int = 5,
        where: Optional[Dict[str, Any]] = None,
        preprocess_query: bool = True
    ) -> List[Dict[str, Any]]:
        """
        Search for relevant documents using semantic search
        
        Args:
            query: Search query
            n_results: Number of results to return
            where: Metadata filter (optional)
            preprocess_query: Whether to preprocess the query
            
        Returns:
            List[Dict]: Search results with text, metadata, and score
        """
        if not query or not query.strip():
            logger.warning("Empty query provided")
            return []
        
        # Preprocess query if enabled
        if preprocess_query:
            original_query = query
            query = self.text_preprocessor.preprocess(query)
            logger.debug(f"Preprocessed query: '{original_query}' -> '{query}'")
        
        # Generate query embedding
        logger.debug(f"Searching for: {query}")
        query_embedding = self.embedding_generator.generate_embedding(query)
        
        # Search in ChromaDB
        results = self.chroma_client.query(
            collection_name=self.collection_name,
            query_embeddings=[query_embedding],
            n_results=n_results,
            where=where
        )
        
        # Format results
        formatted_results = []
        
        if results and results.get('documents') and results['documents'][0]:
            documents = results['documents'][0]
            metadatas = results.get('metadatas', [[]])[0]
            distances = results.get('distances', [[]])[0]
            ids = results.get('ids', [[]])[0]
            
            for idx, (doc, metadata, distance, doc_id) in enumerate(
                zip(documents, metadatas, distances, ids)
            ):
                # Convert distance to similarity score (cosine distance -> similarity)
                similarity = 1.0 - distance
                
                formatted_results.append({
                    'rank': idx + 1,
                    'id': doc_id,
                    'text': doc,
                    'metadata': metadata,
                    'similarity': similarity,
                    'distance': distance
                })
        
        logger.info(f"Found {len(formatted_results)} results for query")
        return formatted_results
    
    def search_with_context(
        self,
        query: str,
        n_results: int = 5,
        context_window: int = 1,
        where: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        Search with expanded context (neighboring chunks)
        
        Args:
            query: Search query
            n_results: Number of results to return
            context_window: Number of neighboring chunks to include on each side
            where: Metadata filter
            
        Returns:
            List[Dict]: Search results with expanded context
        """
        # First, get the main results
        results = self.search(query, n_results, where)
        
        if context_window == 0:
            return results
        
        # For each result, try to fetch neighboring chunks
        expanded_results = []
        
        for result in results:
            # Parse the chunk ID to get neighbors
            chunk_id = result['id']
            metadata = result['metadata']
            
            # Try to get chunk index from ID or metadata
            if 'chunk_index' in metadata:
                chunk_idx = metadata['chunk_index']
                total_chunks = metadata.get('total_chunks', chunk_idx + 1)
                file_hash = metadata.get('file_hash', '')
                
                # Calculate neighbor indices
                start_idx = max(0, chunk_idx - context_window)
                end_idx = min(total_chunks, chunk_idx + context_window + 1)
                
                # Fetch neighbor chunks
                neighbor_ids = [
                    f"{file_hash}_{i}" 
                    for i in range(start_idx, end_idx)
                    if i != chunk_idx
                ]
                
                # Get neighbors from ChromaDB
                neighbors = []
                if neighbor_ids:
                    try:
                        neighbor_results = self.chroma_client.get_documents(
                            collection_name=self.collection_name,
                            ids=neighbor_ids
                        )
                        
                        if neighbor_results and neighbor_results.get('documents'):
                            for doc, meta in zip(
                                neighbor_results['documents'],
                                neighbor_results.get('metadatas', [])
                            ):
                                neighbors.append({
                                    'text': doc,
                                    'metadata': meta
                                })
                    except Exception as e:
                        logger.warning(f"Failed to fetch neighbors: {e}")
                
                # Sort neighbors by chunk index
                neighbors.sort(key=lambda x: x['metadata'].get('chunk_index', 0))
                
                # Add expanded context to result
                result['context_before'] = [
                    n for n in neighbors 
                    if n['metadata'].get('chunk_index', 0) < chunk_idx
                ]
                result['context_after'] = [
                    n for n in neighbors 
                    if n['metadata'].get('chunk_index', 0) > chunk_idx
                ]
            
            expanded_results.append(result)
        
        return expanded_results
    
    def get_document_info(self, file_hash: str) -> Dict[str, Any]:
        """
        Get information about an ingested document
        
        Args:
            file_hash: Hash of the document
            
        Returns:
            Dict: Document information
        """
        try:
            # Query all chunks with this file hash
            results = self.chroma_client.query(
                collection_name=self.collection_name,
                query_embeddings=None,
                n_results=10000,
                where={"file_hash": file_hash}
            )
            
            if not results or not results.get('metadatas'):
                return {
                    "found": False,
                    "file_hash": file_hash
                }
            
            metadatas = results['metadatas'][0] if results['metadatas'] else []
            
            if not metadatas:
                return {
                    "found": False,
                    "file_hash": file_hash
                }
            
            # Get info from first chunk's metadata
            first_meta = metadatas[0]
            
            return {
                "found": True,
                "file_hash": file_hash,
                "filename": first_meta.get('filename'),
                "file_path": first_meta.get('file_path'),
                "file_type": first_meta.get('file_type'),
                "file_size": first_meta.get('file_size'),
                "total_chunks": len(metadatas),
                "processed_at": first_meta.get('processed_at'),
                "created_at": first_meta.get('created_at'),
                "modified_at": first_meta.get('modified_at'),
            }
            
        except Exception as e:
            logger.error(f"Failed to get document info: {e}")
            return {
                "found": False,
                "file_hash": file_hash,
                "error": str(e)
            }
    
    def delete_document(self, file_hash: str) -> Dict[str, Any]:
        """
        Delete all chunks of a document from the retrieval system
        
        Args:
            file_hash: Hash of the document to delete
            
        Returns:
            Dict: Deletion result
        """
        try:
            logger.info(f"Deleting document with hash: {file_hash}")
            
            # Get document info first
            doc_info = self.get_document_info(file_hash)
            
            if not doc_info.get('found'):
                return {
                    "success": False,
                    "file_hash": file_hash,
                    "error": "Document not found"
                }
            
            # Delete all chunks with this file hash
            # ChromaDB doesn't support delete by metadata filter directly,
            # so we need to get IDs first
            results = self.chroma_client.query(
                collection_name=self.collection_name,
                query_embeddings=None,
                n_results=10000,
                where={"file_hash": file_hash}
            )
            
            if results and results.get('ids'):
                chunk_ids = results['ids'][0] if results['ids'] else []
                
                if chunk_ids:
                    self.chroma_client.delete_documents(
                        collection_name=self.collection_name,
                        ids=chunk_ids
                    )
                    
                    logger.info(f"Deleted {len(chunk_ids)} chunks")
                    
                    return {
                        "success": True,
                        "file_hash": file_hash,
                        "chunks_deleted": len(chunk_ids),
                        "filename": doc_info.get('filename')
                    }
            
            return {
                "success": False,
                "file_hash": file_hash,
                "error": "No chunks found to delete"
            }
            
        except Exception as e:
            logger.error(f"Failed to delete document: {e}")
            return {
                "success": False,
                "file_hash": file_hash,
                "error": str(e)
            }
    
    def list_documents(self, limit: int = 100) -> List[Dict[str, Any]]:
        """
        List all ingested documents
        
        Args:
            limit: Maximum number of documents to return
            
        Returns:
            List[Dict]: List of document information
        """
        try:
            # Get all documents from collection
            count = self.chroma_client.count_documents(self.collection_name)
            
            if count == 0:
                return []
            
            # Get all documents (up to limit)
            results = self.chroma_client.get_documents(
                collection_name=self.collection_name,
                limit=min(count, limit * 100)  # Fetch more to account for chunks
            )
            
            if not results or not results.get('metadatas'):
                return []
            
            # Group by file hash
            documents_by_hash = {}
            
            for metadata in results['metadatas']:
                file_hash = metadata.get('file_hash')
                if not file_hash:
                    continue
                
                if file_hash not in documents_by_hash:
                    documents_by_hash[file_hash] = {
                        "file_hash": file_hash,
                        "filename": metadata.get('filename'),
                        "file_path": metadata.get('file_path'),
                        "file_type": metadata.get('file_type'),
                        "file_size": metadata.get('file_size'),
                        "processed_at": metadata.get('processed_at'),
                        "chunks": 0
                    }
                
                documents_by_hash[file_hash]['chunks'] += 1
            
            # Convert to list and sort by processed_at
            documents = list(documents_by_hash.values())
            documents.sort(
                key=lambda x: x.get('processed_at', ''),
                reverse=True
            )
            
            return documents[:limit]
            
        except Exception as e:
            logger.error(f"Failed to list documents: {e}")
            return []
    
    def get_collection_stats(self) -> Dict[str, Any]:
        """
        Get statistics about the collection
        
        Returns:
            Dict: Collection statistics
        """
        try:
            count = self.chroma_client.count_documents(self.collection_name)
            documents = self.list_documents(limit=10000)
            
            return {
                "collection_name": self.collection_name,
                "total_chunks": count,
                "total_documents": len(documents),
                "embedding_dimension": self.embedding_generator.get_embedding_dimension(),
                "model_name": self.embedding_generator.model_name,
            }
            
        except Exception as e:
            logger.error(f"Failed to get collection stats: {e}")
            return {
                "collection_name": self.collection_name,
                "error": str(e)
            }


def create_retriever(collection_name: str = "documents") -> DocumentRetriever:
    """
    Create a document retriever with default configuration
    
    Args:
        collection_name: Name of ChromaDB collection
        
    Returns:
        DocumentRetriever: Configured retriever
    """
    return DocumentRetriever(collection_name=collection_name)
