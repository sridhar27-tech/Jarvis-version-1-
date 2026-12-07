"""
Document Processor
Handles document ingestion, parsing, and chunking for RAG system
Supports PDF, TXT, DOCX formats
"""

import logging
import os
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime
import hashlib

try:
    from pypdf import PdfReader
except ImportError:
    PdfReader = None

try:
    from docx import Document as DocxDocument
except ImportError:
    DocxDocument = None

from .text_preprocessor import TextPreprocessor, create_preprocessor

logger = logging.getLogger(__name__)


class DocumentProcessor:
    """
    Processes documents for RAG system
    Supports PDF, TXT, and DOCX files
    """
    
    SUPPORTED_FORMATS = {'.pdf', '.txt', '.docx', '.doc'}
    
    def __init__(self, default_chunk_size: int = 1000, default_overlap: int = 200, use_preprocessing: bool = True):
        """
        Initialize document processor
        
        Args:
            default_chunk_size: Default size for text chunks
            default_overlap: Default overlap between chunks
            use_preprocessing: Whether to apply text preprocessing
        """
        self.default_chunk_size = default_chunk_size
        self.default_overlap = default_overlap
        self.use_preprocessing = use_preprocessing
        
        # Initialize text preprocessor
        if use_preprocessing:
            self.preprocessor = create_preprocessor(preset="balanced")
        else:
            self.preprocessor = None
        
        logger.info(f"DocumentProcessor initialized (chunk_size={default_chunk_size}, overlap={default_overlap}, preprocessing={use_preprocessing})")
    
    def process_document(
        self, 
        file_path: str,
        chunk_size: Optional[int] = None,
        overlap: Optional[int] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        Process a document file into chunks with metadata
        
        Args:
            file_path: Path to document file
            chunk_size: Size of each chunk (overrides default)
            overlap: Overlap between chunks (overrides default)
            metadata: Additional metadata to attach to chunks
            
        Returns:
            List[Dict]: List of document chunks with metadata
            
        Raises:
            ValueError: If file format is not supported
            FileNotFoundError: If file doesn't exist
        """
        file_path = Path(file_path)
        
        if not file_path.exists():
            raise FileNotFoundError(f"Document not found: {file_path}")
        
        if file_path.suffix.lower() not in self.SUPPORTED_FORMATS:
            raise ValueError(
                f"Unsupported file format: {file_path.suffix}. "
                f"Supported formats: {', '.join(self.SUPPORTED_FORMATS)}"
            )
        
        logger.info(f"Processing document: {file_path.name}")
        
        # Extract text based on file type
        text = self._extract_text(file_path)
        
        if not text.strip():
            logger.warning(f"No text extracted from {file_path.name}")
            return []
        
        # Apply preprocessing if enabled
        if self.use_preprocessing and self.preprocessor:
            original_length = len(text)
            text = self.preprocessor.preprocess(text)
            logger.debug(f"Preprocessed text: {original_length} -> {len(text)} chars")
        
        # Generate document metadata
        doc_metadata = self._generate_metadata(file_path, metadata)
        
        # Chunk the text
        chunk_size = chunk_size or self.default_chunk_size
        overlap = overlap or self.default_overlap
        chunks = self.chunk_text(text, chunk_size, overlap)
        
        # Create chunk documents with metadata
        documents = []
        for idx, chunk in enumerate(chunks):
            chunk_metadata = {
                **doc_metadata,
                'chunk_index': idx,
                'total_chunks': len(chunks),
                'chunk_size': len(chunk),
            }
            documents.append({
                'text': chunk,
                'metadata': chunk_metadata
            })
        
        logger.info(f"Processed {file_path.name}: {len(documents)} chunks created")
        return documents
    
    def _extract_text(self, file_path: Path) -> str:
        """
        Extract text from document based on file type
        
        Args:
            file_path: Path to document
            
        Returns:
            str: Extracted text
        """
        ext = file_path.suffix.lower()
        
        try:
            if ext == '.txt':
                return self._extract_from_txt(file_path)
            elif ext == '.pdf':
                return self._extract_from_pdf(file_path)
            elif ext in {'.docx', '.doc'}:
                return self._extract_from_docx(file_path)
            else:
                raise ValueError(f"Unsupported format: {ext}")
        except Exception as e:
            logger.error(f"Error extracting text from {file_path.name}: {e}")
            raise
    
    def _extract_from_txt(self, file_path: Path) -> str:
        """Extract text from TXT file"""
        encodings = ['utf-8', 'latin-1', 'cp1252']
        
        for encoding in encodings:
            try:
                with open(file_path, 'r', encoding=encoding) as f:
                    return f.read()
            except UnicodeDecodeError:
                continue
        
        # Fallback: read as binary and decode with errors='ignore'
        with open(file_path, 'rb') as f:
            return f.read().decode('utf-8', errors='ignore')
    
    def _extract_from_pdf(self, file_path: Path) -> str:
        """Extract text from PDF file"""
        if PdfReader is None:
            raise ImportError("pypdf is required for PDF processing. Install with: pip install pypdf")
        
        try:
            reader = PdfReader(str(file_path))
            text_parts = []
            
            for page_num, page in enumerate(reader.pages):
                try:
                    page_text = page.extract_text()
                    if page_text:
                        text_parts.append(page_text)
                except Exception as e:
                    logger.warning(f"Failed to extract text from page {page_num + 1}: {e}")
            
            return '\n\n'.join(text_parts)
        except Exception as e:
            logger.error(f"PDF extraction failed: {e}")
            raise
    
    def _extract_from_docx(self, file_path: Path) -> str:
        """Extract text from DOCX file"""
        if DocxDocument is None:
            raise ImportError("python-docx is required for DOCX processing. Install with: pip install python-docx")
        
        try:
            doc = DocxDocument(str(file_path))
            text_parts = []
            
            # Extract from paragraphs
            for para in doc.paragraphs:
                if para.text.strip():
                    text_parts.append(para.text)
            
            # Extract from tables
            for table in doc.tables:
                for row in table.rows:
                    row_text = ' | '.join(cell.text.strip() for cell in row.cells)
                    if row_text.strip():
                        text_parts.append(row_text)
            
            return '\n\n'.join(text_parts)
        except Exception as e:
            logger.error(f"DOCX extraction failed: {e}")
            raise
    
    def _generate_metadata(self, file_path: Path, additional_metadata: Optional[Dict] = None) -> Dict[str, Any]:
        """
        Generate metadata for document
        
        Args:
            file_path: Path to document
            additional_metadata: Additional metadata to include
            
        Returns:
            Dict: Document metadata
        """
        stat = file_path.stat()
        
        # Generate file hash for deduplication
        with open(file_path, 'rb') as f:
            file_hash = hashlib.sha256(f.read()).hexdigest()
        
        metadata = {
            'filename': file_path.name,
            'file_path': str(file_path.absolute()),
            'file_type': file_path.suffix.lower(),
            'file_size': stat.st_size,
            'file_hash': file_hash,
            'created_at': datetime.fromtimestamp(stat.st_ctime).isoformat(),
            'modified_at': datetime.fromtimestamp(stat.st_mtime).isoformat(),
            'processed_at': datetime.now().isoformat(),
        }
        
        if additional_metadata:
            metadata.update(additional_metadata)
        
        return metadata
    
    def chunk_text(self, text: str, chunk_size: int = 1000, overlap: int = 200) -> List[str]:
        """
        Split text into overlapping chunks
        Uses sentence-aware splitting when possible
        
        Args:
            text: Input text
            chunk_size: Maximum size of each chunk (characters)
            overlap: Overlap between chunks (characters)
            
        Returns:
            List[str]: Text chunks
        """
        if not text or len(text) <= chunk_size:
            return [text] if text else []
        
        chunks = []
        start = 0
        
        while start < len(text):
            # Calculate end position
            end = start + chunk_size
            
            # If this is not the last chunk, try to break at sentence boundary
            if end < len(text):
                # Look for sentence endings in the overlap region
                search_start = max(start, end - overlap)
                chunk_text = text[start:end]
                
                # Try to find sentence boundary (., !, ?, \n\n)
                sentence_ends = [
                    chunk_text.rfind('. ', search_start - start),
                    chunk_text.rfind('.\n', search_start - start),
                    chunk_text.rfind('! ', search_start - start),
                    chunk_text.rfind('? ', search_start - start),
                    chunk_text.rfind('\n\n', search_start - start),
                ]
                
                # Find the latest sentence boundary
                best_break = max(sentence_ends)
                
                if best_break > 0:
                    # Break at sentence boundary
                    end = start + best_break + 2  # +2 to include the period and space
            
            # Extract chunk
            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)
            
            # Move start position with overlap
            start = end - overlap if end < len(text) else len(text)
        
        logger.debug(f"Text split into {len(chunks)} chunks")
        return chunks
    
    def semantic_chunk_text(
        self,
        text: str,
        max_chunk_size: int = 1000,
        min_chunk_size: int = 100,
        overlap: int = 50
    ) -> List[str]:
        """
        Split text into semantic chunks based on paragraphs and sentences
        
        Args:
            text: Input text
            max_chunk_size: Maximum characters per chunk
            min_chunk_size: Minimum characters per chunk
            overlap: Overlap between chunks
            
        Returns:
            List[str]: Semantic text chunks
        """
        if not self.preprocessor:
            # Fallback to regular chunking if preprocessor not available
            return self.chunk_text(text, max_chunk_size, overlap)
        
        chunk_dicts = self.preprocessor.semantic_chunk(
            text, max_chunk_size, min_chunk_size, overlap
        )
        
        # Extract just the text from chunk dictionaries
        chunks = [chunk['text'] for chunk in chunk_dicts]
        logger.debug(f"Text split into {len(chunks)} semantic chunks")
        return chunks
    
    def process_batch(
        self,
        file_paths: List[str],
        chunk_size: Optional[int] = None,
        overlap: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        Process multiple documents in batch
        
        Args:
            file_paths: List of file paths to process
            chunk_size: Size of each chunk (overrides default)
            overlap: Overlap between chunks (overrides default)
            
        Returns:
            List[Dict]: All document chunks from all files
        """
        all_documents = []
        
        for file_path in file_paths:
            try:
                documents = self.process_document(file_path, chunk_size, overlap)
                all_documents.extend(documents)
            except Exception as e:
                logger.error(f"Failed to process {file_path}: {e}")
                continue
        
        logger.info(f"Batch processed {len(file_paths)} files: {len(all_documents)} total chunks")
        return all_documents
    
    def get_document_stats(self, file_path: str) -> Dict[str, Any]:
        """
        Get statistics about a document without full processing
        
        Args:
            file_path: Path to document
            
        Returns:
            Dict: Document statistics
        """
        file_path = Path(file_path)
        
        if not file_path.exists():
            raise FileNotFoundError(f"Document not found: {file_path}")
        
        text = self._extract_text(file_path)
        stat = file_path.stat()
        
        return {
            'filename': file_path.name,
            'file_type': file_path.suffix.lower(),
            'file_size': stat.st_size,
            'text_length': len(text),
            'estimated_chunks': (len(text) // self.default_chunk_size) + 1,
            'word_count': len(text.split()),
            'line_count': text.count('\n') + 1,
        }
