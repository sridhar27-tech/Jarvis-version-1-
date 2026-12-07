"""
Standalone test for DocumentProcessor (no dependencies on other modules)
"""

from pathlib import Path
import sys

# Import only the document processor directly
sys.path.insert(0, str(Path(__file__).parent))
from core.rag.document_processor import DocumentProcessor


def main():
    print("Testing DocumentProcessor Implementation")
    print("=" * 50)
    
    # Test 1: TXT file processing
    print("\n=== Test 1: TXT Processing ===")
    test_file = Path(__file__).parent / "test_sample.txt"
    test_content = """This is a test document for JARVIS v2.0 RAG system.

The document processor should be able to extract this text and chunk it appropriately.
This includes handling multiple paragraphs and maintaining context.

Here's another paragraph to make it more interesting.
The chunking algorithm should break text at sentence boundaries when possible.
We need enough text here to create multiple chunks for proper testing.

Additional paragraph to ensure we have sufficient content for chunking.
The processor will split this into manageable pieces."""
    
    test_file.write_text(test_content)
    
    try:
        processor = DocumentProcessor(default_chunk_size=150, default_overlap=30)
        documents = processor.process_document(str(test_file))
        
        print(f"✓ Processed TXT file successfully")
        print(f"✓ Created {len(documents)} chunks")
        print(f"✓ First chunk preview: {documents[0]['text'][:80]}...")
        print(f"✓ Metadata fields: {', '.join(documents[0]['metadata'].keys())}")
        print(f"✓ File hash: {documents[0]['metadata']['file_hash'][:16]}...")
    except Exception as e:
        print(f"✗ TXT processing failed: {e}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        if test_file.exists():
            test_file.unlink()
    
    # Test 2: Text chunking algorithm
    print("\n=== Test 2: Text Chunking ===")
    text = "This is sentence one. This is sentence two. This is sentence three. " * 5
    chunks = processor.chunk_text(text, chunk_size=100, overlap=20)
    print(f"✓ Original text: {len(text)} characters")
    print(f"✓ Created {len(chunks)} chunks")
    for i, chunk in enumerate(chunks[:3]):  # Show first 3
        print(f"  Chunk {i}: {len(chunk)} chars")
    
    # Test 3: Document stats
    print("\n=== Test 3: Document Stats ===")
    test_file2 = Path(__file__).parent / "test_stats.txt"
    test_file2.write_text("Line 1\nLine 2\nLine 3\nThis is a test with multiple words.")
    
    try:
        stats = processor.get_document_stats(str(test_file2))
        print(f"✓ Filename: {stats['filename']}")
        print(f"✓ File type: {stats['file_type']}")
        print(f"✓ Text length: {stats['text_length']} chars")
        print(f"✓ Word count: {stats['word_count']}")
        print(f"✓ Estimated chunks: {stats['estimated_chunks']}")
    finally:
        if test_file2.exists():
            test_file2.unlink()
    
    print("\n" + "=" * 50)
    print("All tests passed! ✓")
    return True


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
