"""
Quick test script for DocumentProcessor
"""

import os
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from core.rag.document_processor import DocumentProcessor


def test_txt_processing():
    """Test TXT file processing"""
    print("\n=== Testing TXT Processing ===")
    
    # Create test file
    test_file = Path(__file__).parent / "test_sample.txt"
    test_content = """This is a test document for JARVIS v2.0 RAG system.

The document processor should be able to extract this text and chunk it appropriately.
This includes handling multiple paragraphs and maintaining context.

Here's another paragraph to make it more interesting.
The chunking algorithm should break text at sentence boundaries when possible."""
    
    test_file.write_text(test_content)
    
    try:
        processor = DocumentProcessor(chunk_size=100, overlap=20)
        documents = processor.process_document(str(test_file))
        
        print(f"✓ Processed TXT file: {len(documents)} chunks created")
        print(f"✓ First chunk: {documents[0]['text'][:50]}...")
        print(f"✓ Metadata keys: {list(documents[0]['metadata'].keys())}")
        
        return True
    except Exception as e:
        print(f"✗ TXT processing failed: {e}")
        return False
    finally:
        if test_file.exists():
            test_file.unlink()


def test_chunking():
    """Test text chunking"""
    print("\n=== Testing Text Chunking ===")
    
    processor = DocumentProcessor(chunk_size=50, overlap=10)
    
    text = "This is sentence one. This is sentence two. This is sentence three. This is sentence four. This is sentence five."
    chunks = processor.chunk_text(text, chunk_size=50, overlap=10)
    
    print(f"✓ Original text: {len(text)} chars")
    print(f"✓ Created {len(chunks)} chunks")
    for i, chunk in enumerate(chunks):
        print(f"  Chunk {i}: {len(chunk)} chars - {chunk[:40]}...")
    
    return len(chunks) > 1


def test_stats():
    """Test document stats"""
    print("\n=== Testing Document Stats ===")
    
    # Create test file
    test_file = Path(__file__).parent / "test_stats.txt"
    test_content = "Line 1\nLine 2\nLine 3\nThis is a longer line with more words."
    test_file.write_text(test_content)
    
    try:
        processor = DocumentProcessor()
        stats = processor.get_document_stats(str(test_file))
        
        print(f"✓ Filename: {stats['filename']}")
        print(f"✓ File type: {stats['file_type']}")
        print(f"✓ Text length: {stats['text_length']}")
        print(f"✓ Word count: {stats['word_count']}")
        print(f"✓ Line count: {stats['line_count']}")
        
        return True
    except Exception as e:
        print(f"✗ Stats failed: {e}")
        return False
    finally:
        if test_file.exists():
            test_file.unlink()


if __name__ == "__main__":
    print("Testing DocumentProcessor Implementation")
    print("=" * 50)
    
    results = []
    results.append(("TXT Processing", test_txt_processing()))
    results.append(("Text Chunking", test_chunking()))
    results.append(("Document Stats", test_stats()))
    
    print("\n" + "=" * 50)
    print("Test Results:")
    for test_name, passed in results:
        status = "PASSED ✓" if passed else "FAILED ✗"
        print(f"  {test_name}: {status}")
    
    all_passed = all(result[1] for result in results)
    print("\n" + ("All tests passed! ✓" if all_passed else "Some tests failed ✗"))
    sys.exit(0 if all_passed else 1)
