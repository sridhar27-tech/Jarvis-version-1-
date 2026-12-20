"""
RAG API Routes
Endpoints for document ingestion and semantic search
"""

from fastapi import APIRouter, UploadFile, File, HTTPException, Query
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
import logging
import tempfile
import os
from pathlib import Path

from core.rag import DocumentRetriever, create_retriever

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/rag", tags=["RAG"])

# Global retriever instance
_retriever: Optional[DocumentRetriever] = None


def get_retriever() -> DocumentRetriever:
    """Get or create global retriever instance"""
    global _retriever
    if _retriever is None:
        _retriever = create_retriever("documents")
    return _retriever


# Request/Response Models
class SearchRequest(BaseModel):
    """Search request model"""
    query: str = Field(..., description="Search query")
    n_results: int = Field(5, ge=1, le=50, description="Number of results")
    include_context: bool = Field(False, description="Include surrounding chunks")
    context_window: int = Field(1, ge=0, le=5, description="Context window size")
    filter: Optional[Dict[str, Any]] = Field(None, description="Metadata filter")


class SearchResult(BaseModel):
    """Search result model"""
    rank: int
    id: str
    text: str
    metadata: Dict[str, Any]
    similarity: float
    distance: float
    context_before: Optional[List[Dict[str, Any]]] = None
    context_after: Optional[List[Dict[str, Any]]] = None


class SearchResponse(BaseModel):
    """Search response model"""
    query: str
    results: List[SearchResult]
    total_results: int


class DocumentInfo(BaseModel):
    """Document information model"""
    file_hash: str
    filename: Optional[str]
    file_path: Optional[str]
    file_type: Optional[str]
    file_size: Optional[int]
    total_chunks: int
    processed_at: Optional[str]


class CollectionStats(BaseModel):
    """Collection statistics model"""
    collection_name: str
    total_chunks: int
    total_documents: int
    embedding_dimension: int
    model_name: str


# Endpoints

@router.post("/upload", response_model=Dict[str, Any])
async def upload_document(
    file: UploadFile = File(...),
    metadata: Optional[str] = None
):
    """
    Upload and ingest a document into the RAG system
    
    - **file**: Document file (PDF, TXT, DOCX)
    - **metadata**: Optional JSON metadata string
    """
    try:
        retriever = get_retriever()
        
        # Validate file type
        allowed_extensions = {'.pdf', '.txt', '.docx', '.doc'}
        file_ext = Path(file.filename).suffix.lower()
        
        if file_ext not in allowed_extensions:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported file type: {file_ext}. Allowed: {', '.join(allowed_extensions)}"
            )
        
        # Save uploaded file to temporary location
        with tempfile.NamedTemporaryFile(delete=False, suffix=file_ext) as tmp_file:
            content = await file.read()
            tmp_file.write(content)
            tmp_path = tmp_file.name
        
        try:
            # Parse metadata if provided
            import json
            parsed_metadata = None
            if metadata:
                try:
                    parsed_metadata = json.loads(metadata)
                except json.JSONDecodeError:
                    raise HTTPException(status_code=400, detail="Invalid metadata JSON")
            
            # Add source filename to metadata
            if parsed_metadata is None:
                parsed_metadata = {}
            parsed_metadata['source_filename'] = file.filename
            
            # Ingest the document
            result = retriever.ingest_document(tmp_path, metadata=parsed_metadata)
            
            if not result['success']:
                raise HTTPException(
                    status_code=500,
                    detail=f"Failed to ingest document: {result.get('error', 'Unknown error')}"
                )
            
            return {
                "success": True,
                "message": f"Document '{file.filename}' ingested successfully",
                "filename": file.filename,
                "file_hash": result['file_hash'],
                "chunks_created": result['chunks_created']
            }
            
        finally:
            # Clean up temporary file
            try:
                os.unlink(tmp_path)
            except Exception as e:
                logger.warning(f"Failed to delete temp file: {e}")
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Upload failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/search", response_model=SearchResponse)
async def search_documents(request: SearchRequest):
    """
    Search for relevant documents using semantic search
    
    - **query**: Search query text
    - **n_results**: Number of results to return (1-50)
    - **include_context**: Include surrounding chunks for context
    - **context_window**: Number of neighboring chunks to include
    - **filter**: Optional metadata filter
    """
    try:
        retriever = get_retriever()
        
        # Perform search
        if request.include_context:
            results = retriever.search_with_context(
                query=request.query,
                n_results=request.n_results,
                context_window=request.context_window,
                where=request.filter
            )
        else:
            results = retriever.search(
                query=request.query,
                n_results=request.n_results,
                where=request.filter
            )
        
        return SearchResponse(
            query=request.query,
            results=[SearchResult(**r) for r in results],
            total_results=len(results)
        )
    
    except Exception as e:
        logger.error(f"Search failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/documents", response_model=List[DocumentInfo])
async def list_documents(limit: int = Query(100, ge=1, le=1000)):
    """
    List all ingested documents
    
    - **limit**: Maximum number of documents to return
    """
    try:
        retriever = get_retriever()
        documents = retriever.list_documents(limit=limit)
        
        return [DocumentInfo(**doc) for doc in documents]
    
    except Exception as e:
        logger.error(f"List documents failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/documents/{file_hash}", response_model=DocumentInfo)
async def get_document_info(file_hash: str):
    """
    Get information about a specific document
    
    - **file_hash**: Hash of the document
    """
    try:
        retriever = get_retriever()
        doc_info = retriever.get_document_info(file_hash)
        
        if not doc_info.get('found'):
            raise HTTPException(status_code=404, detail="Document not found")
        
        return DocumentInfo(**doc_info)
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Get document info failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/documents/{file_hash}")
async def delete_document(file_hash: str):
    """
    Delete a document from the RAG system
    
    - **file_hash**: Hash of the document to delete
    """
    try:
        retriever = get_retriever()
        result = retriever.delete_document(file_hash)
        
        if not result['success']:
            raise HTTPException(
                status_code=404 if 'not found' in result.get('error', '').lower() else 500,
                detail=result.get('error', 'Failed to delete document')
            )
        
        return {
            "success": True,
            "message": f"Document '{result.get('filename', file_hash)}' deleted",
            "chunks_deleted": result['chunks_deleted']
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Delete document failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/stats", response_model=CollectionStats)
async def get_collection_stats():
    """
    Get statistics about the RAG collection
    """
    try:
        retriever = get_retriever()
        stats = retriever.get_collection_stats()
        
        if 'error' in stats:
            raise HTTPException(status_code=500, detail=stats['error'])
        
        return CollectionStats(**stats)
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Get stats failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/clear")
async def clear_collection():
    """
    Clear all documents from the RAG collection
    WARNING: This action cannot be undone
    """
    try:
        retriever = get_retriever()
        
        # Get current stats
        stats = retriever.get_collection_stats()
        total_docs = stats.get('total_documents', 0)
        
        # Delete the collection and recreate it
        retriever.chroma_client.delete_collection(retriever.collection_name)
        retriever.collection = retriever.chroma_client.get_or_create_collection(
            retriever.collection_name
        )
        
        return {
            "success": True,
            "message": f"Cleared {total_docs} documents from collection",
            "documents_deleted": total_docs
        }
    
    except Exception as e:
        logger.error(f"Clear collection failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))
