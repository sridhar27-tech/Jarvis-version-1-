"""
Text Preprocessing
Advanced text cleaning, normalization, and preprocessing for RAG system
"""

import logging
import re
from typing import List, Dict, Optional, Set
from unicodedata import normalize as unicode_normalize

logger = logging.getLogger(__name__)


class TextPreprocessor:
    """
    Preprocesses text for better RAG performance
    Handles cleaning, normalization, and semantic chunking
    """
    
    # Common stop words (minimal set for better semantic search)
    COMMON_STOP_WORDS = {
        'a', 'an', 'and', 'are', 'as', 'at', 'be', 'by', 'for', 
        'from', 'has', 'he', 'in', 'is', 'it', 'its', 'of', 'on', 
        'that', 'the', 'to', 'was', 'will', 'with'
    }
    
    # Sentence boundary markers
    SENTENCE_ENDINGS = {'.', '!', '?', '...', '.\n', '!\n', '?\n'}
    
    def __init__(
        self, 
        remove_urls: bool = True,
        remove_emails: bool = True,
        remove_extra_whitespace: bool = True,
        normalize_unicode: bool = True,
        lowercase: bool = False,
        remove_punctuation: bool = False,
        min_word_length: int = 2,
        max_word_length: int = 50
    ):
        """
        Initialize text preprocessor
        
        Args:
            remove_urls: Remove URLs from text
            remove_emails: Remove email addresses
            remove_extra_whitespace: Normalize whitespace
            normalize_unicode: Normalize unicode characters
            lowercase: Convert to lowercase
            remove_punctuation: Remove punctuation (not recommended for semantic search)
            min_word_length: Minimum word length to keep
            max_word_length: Maximum word length to keep
        """
        self.remove_urls = remove_urls
        self.remove_emails = remove_emails
        self.remove_extra_whitespace = remove_extra_whitespace
        self.normalize_unicode = normalize_unicode
        self.lowercase = lowercase
        self.remove_punctuation = remove_punctuation
        self.min_word_length = min_word_length
        self.max_word_length = max_word_length
        
        # Compile regex patterns for performance
        self._compile_patterns()
        
        logger.info("TextPreprocessor initialized")
    
    def _compile_patterns(self):
        """Compile regex patterns for better performance"""
        self.url_pattern = re.compile(
            r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+'
        )
        self.email_pattern = re.compile(
            r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        )
        self.multiple_spaces = re.compile(r'\s+')
        self.multiple_newlines = re.compile(r'\n{3,}')
        self.punctuation_pattern = re.compile(r'[^\w\s]')
        self.non_ascii_pattern = re.compile(r'[^\x00-\x7F]+')
    
    def preprocess(self, text: str) -> str:
        """
        Apply all preprocessing steps to text
        
        Args:
            text: Input text
            
        Returns:
            str: Preprocessed text
        """
        if not text:
            return ""
        
        # Unicode normalization (convert to NFC form)
        if self.normalize_unicode:
            text = unicode_normalize('NFC', text)
        
        # Remove URLs
        if self.remove_urls:
            text = self.url_pattern.sub(' [URL] ', text)
        
        # Remove emails
        if self.remove_emails:
            text = self.email_pattern.sub(' [EMAIL] ', text)
        
        # Remove or normalize special characters
        text = self._clean_special_chars(text)
        
        # Normalize whitespace
        if self.remove_extra_whitespace:
            text = self.multiple_spaces.sub(' ', text)
            text = self.multiple_newlines.sub('\n\n', text)
        
        # Optional: lowercase
        if self.lowercase:
            text = text.lower()
        
        # Optional: remove punctuation (use cautiously)
        if self.remove_punctuation:
            text = self.punctuation_pattern.sub(' ', text)
        
        # Clean up word lengths
        text = self._filter_words(text)
        
        # Final cleanup
        text = text.strip()
        
        return text
    
    def _clean_special_chars(self, text: str) -> str:
        """
        Clean special characters while preserving structure
        
        Args:
            text: Input text
            
        Returns:
            str: Cleaned text
        """
        # Replace common unicode quotes
        text = text.replace('"', '"').replace('"', '"')
        text = text.replace(''', "'").replace(''', "'")
        
        # Replace em/en dashes
        text = text.replace('—', '-').replace('–', '-')
        
        # Replace ellipsis
        text = text.replace('…', '...')
        
        # Remove zero-width characters
        text = text.replace('\u200b', '').replace('\ufeff', '')
        
        # Normalize line endings
        text = text.replace('\r\n', '\n').replace('\r', '\n')
        
        return text
    
    def _filter_words(self, text: str) -> str:
        """
        Filter words by length
        
        Args:
            text: Input text
            
        Returns:
            str: Filtered text
        """
        if self.min_word_length <= 1 and self.max_word_length >= 100:
            return text  # Skip filtering if bounds are very permissive
        
        words = text.split()
        filtered_words = [
            word for word in words 
            if self.min_word_length <= len(word) <= self.max_word_length
        ]
        
        return ' '.join(filtered_words)
    
    def remove_stop_words(self, text: str, custom_stop_words: Optional[Set[str]] = None) -> str:
        """
        Remove stop words from text (use cautiously for semantic search)
        
        Args:
            text: Input text
            custom_stop_words: Custom set of stop words to use instead of default
            
        Returns:
            str: Text with stop words removed
        """
        stop_words = custom_stop_words or self.COMMON_STOP_WORDS
        
        words = text.split()
        filtered_words = [
            word for word in words 
            if word.lower() not in stop_words
        ]
        
        return ' '.join(filtered_words)
    
    def extract_sentences(self, text: str) -> List[str]:
        """
        Extract sentences from text
        
        Args:
            text: Input text
            
        Returns:
            List[str]: List of sentences
        """
        # Split by sentence boundaries
        sentences = []
        current = []
        
        # Split into tokens
        tokens = re.split(r'([.!?]\s+|\.\.\.|\n\n)', text)
        
        for token in tokens:
            if not token.strip():
                continue
            
            current.append(token)
            
            # Check if this is a sentence ending
            if any(ending in token for ending in self.SENTENCE_ENDINGS):
                sentence = ''.join(current).strip()
                if sentence:
                    sentences.append(sentence)
                current = []
        
        # Add any remaining text
        if current:
            sentence = ''.join(current).strip()
            if sentence:
                sentences.append(sentence)
        
        return sentences
    
    def semantic_chunk(
        self, 
        text: str, 
        max_chunk_size: int = 1000,
        min_chunk_size: int = 100,
        overlap: int = 50
    ) -> List[Dict[str, any]]:
        """
        Create semantic chunks based on sentence and paragraph boundaries
        
        Args:
            text: Input text
            max_chunk_size: Maximum characters per chunk
            min_chunk_size: Minimum characters per chunk
            overlap: Overlap between chunks in characters
            
        Returns:
            List[Dict]: List of chunks with metadata
        """
        # First, split by paragraphs
        paragraphs = [p.strip() for p in text.split('\n\n') if p.strip()]
        
        chunks = []
        current_chunk = []
        current_size = 0
        
        for para in paragraphs:
            para_size = len(para)
            
            # If single paragraph exceeds max size, split by sentences
            if para_size > max_chunk_size:
                # Save current chunk if exists
                if current_chunk:
                    chunk_text = '\n\n'.join(current_chunk)
                    chunks.append({
                        'text': chunk_text,
                        'size': len(chunk_text),
                        'type': 'paragraph_based'
                    })
                    current_chunk = []
                    current_size = 0
                
                # Split large paragraph by sentences
                sentences = self.extract_sentences(para)
                sent_chunk = []
                sent_size = 0
                
                for sent in sentences:
                    sent_len = len(sent)
                    
                    if sent_size + sent_len > max_chunk_size and sent_chunk:
                        # Save sentence chunk
                        chunk_text = ' '.join(sent_chunk)
                        chunks.append({
                            'text': chunk_text,
                            'size': len(chunk_text),
                            'type': 'sentence_based'
                        })
                        
                        # Keep overlap
                        if overlap > 0 and sent_chunk:
                            overlap_text = ' '.join(sent_chunk[-2:])
                            sent_chunk = [overlap_text]
                            sent_size = len(overlap_text)
                        else:
                            sent_chunk = []
                            sent_size = 0
                    
                    sent_chunk.append(sent)
                    sent_size += sent_len + 1  # +1 for space
                
                # Save remaining sentences
                if sent_chunk:
                    chunk_text = ' '.join(sent_chunk)
                    chunks.append({
                        'text': chunk_text,
                        'size': len(chunk_text),
                        'type': 'sentence_based'
                    })
            
            # Normal paragraph that fits
            elif current_size + para_size > max_chunk_size and current_chunk:
                # Save current chunk
                chunk_text = '\n\n'.join(current_chunk)
                chunks.append({
                    'text': chunk_text,
                    'size': len(chunk_text),
                    'type': 'paragraph_based'
                })
                
                # Start new chunk with overlap
                if overlap > 0 and current_chunk:
                    last_para = current_chunk[-1]
                    if len(last_para) <= overlap * 2:
                        current_chunk = [last_para]
                        current_size = len(last_para)
                    else:
                        overlap_text = last_para[-overlap:]
                        current_chunk = [overlap_text]
                        current_size = overlap
                else:
                    current_chunk = []
                    current_size = 0
                
                current_chunk.append(para)
                current_size += para_size
            else:
                # Add to current chunk
                current_chunk.append(para)
                current_size += para_size + 2  # +2 for \n\n
        
        # Save last chunk
        if current_chunk:
            chunk_text = '\n\n'.join(current_chunk)
            if len(chunk_text) >= min_chunk_size:
                chunks.append({
                    'text': chunk_text,
                    'size': len(chunk_text),
                    'type': 'paragraph_based'
                })
        
        logger.debug(f"Created {len(chunks)} semantic chunks")
        return chunks
    
    def clean_code_blocks(self, text: str) -> str:
        """
        Preserve code blocks while cleaning surrounding text
        
        Args:
            text: Input text
            
        Returns:
            str: Text with preserved code blocks
        """
        # Find code blocks (markdown style)
        code_pattern = re.compile(r'```[\s\S]*?```|`[^`]+`')
        
        code_blocks = []
        placeholder = "[CODE_BLOCK_{}]"
        
        # Extract code blocks
        def save_code(match):
            idx = len(code_blocks)
            code_blocks.append(match.group(0))
            return placeholder.format(idx)
        
        text = code_pattern.sub(save_code, text)
        
        # Clean the remaining text
        text = self.preprocess(text)
        
        # Restore code blocks
        for idx, code in enumerate(code_blocks):
            text = text.replace(placeholder.format(idx), code)
        
        return text
    
    def extract_metadata(self, text: str) -> Dict[str, any]:
        """
        Extract metadata from text
        
        Args:
            text: Input text
            
        Returns:
            Dict: Extracted metadata
        """
        metadata = {
            'char_count': len(text),
            'word_count': len(text.split()),
            'line_count': text.count('\n') + 1,
            'paragraph_count': len([p for p in text.split('\n\n') if p.strip()]),
            'sentence_count': len(self.extract_sentences(text)),
            'has_urls': bool(self.url_pattern.search(text)),
            'has_emails': bool(self.email_pattern.search(text)),
            'has_code': '```' in text or '    ' in text,  # Basic code detection
        }
        
        return metadata


def create_preprocessor(preset: str = "balanced") -> TextPreprocessor:
    """
    Create a text preprocessor with preset configuration
    
    Args:
        preset: Preset name ("minimal", "balanced", "aggressive")
        
    Returns:
        TextPreprocessor: Configured preprocessor
    """
    presets = {
        "minimal": {
            "remove_urls": False,
            "remove_emails": False,
            "remove_extra_whitespace": True,
            "normalize_unicode": True,
            "lowercase": False,
            "remove_punctuation": False,
        },
        "balanced": {
            "remove_urls": True,
            "remove_emails": True,
            "remove_extra_whitespace": True,
            "normalize_unicode": True,
            "lowercase": False,
            "remove_punctuation": False,
        },
        "aggressive": {
            "remove_urls": True,
            "remove_emails": True,
            "remove_extra_whitespace": True,
            "normalize_unicode": True,
            "lowercase": True,
            "remove_punctuation": True,
        }
    }
    
    if preset not in presets:
        raise ValueError(f"Unknown preset: {preset}. Choose from: {list(presets.keys())}")
    
    return TextPreprocessor(**presets[preset])
