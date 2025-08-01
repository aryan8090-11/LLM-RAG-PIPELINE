"""Unit tests for document processor."""

import pytest
import tempfile
import os
from unittest.mock import patch, MagicMock

from app.services.document_processor import DocumentProcessor
from app.core.exceptions import DocumentProcessingError, ValidationError


class TestDocumentProcessor:
    """Test document processor functionality."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.processor = DocumentProcessor()
    
    def test_validate_file_success(self, sample_text_file):
        """Test successful file validation."""
        # Should not raise any exception
        self.processor._validate_file(sample_text_file, "test.txt")
    
    def test_validate_file_not_found(self):
        """Test validation with non-existent file."""
        with pytest.raises(ValidationError, match="File not found"):
            self.processor._validate_file("nonexistent.txt", "test.txt")
    
    def test_validate_file_unsupported_extension(self, sample_text_file):
        """Test validation with unsupported file extension."""
        with pytest.raises(ValidationError, match="File type not supported"):
            self.processor._validate_file(sample_text_file, "test.xyz")
    
    def test_get_file_info(self, sample_text_file):
        """Test getting file information."""
        info = self.processor._get_file_info(sample_text_file, "test.txt")
        
        assert "file_size" in info
        assert "file_type" in info
        assert "mime_type" in info
        assert info["file_type"] == "txt"
        assert info["file_size"] > 0
    
    @pytest.mark.asyncio
    async def test_process_text_file(self, sample_text_file):
        """Test processing a text file."""
        content, page_count = await self.processor._process_text(sample_text_file)
        
        assert isinstance(content, str)
        assert len(content) > 0
        assert isinstance(page_count, int)
        assert page_count > 0
        assert "RAG pipeline" in content
    
    @pytest.mark.asyncio
    async def test_process_empty_text_file(self):
        """Test processing an empty text file."""
        with tempfile.NamedTemporaryFile(mode='w', suffix=".txt", delete=False) as temp_file:
            temp_file.write("")
            temp_file.flush()
            
            with pytest.raises(DocumentProcessingError, match="Text file is empty"):
                await self.processor._process_text(temp_file.name)
            
            os.unlink(temp_file.name)
    
    def test_split_into_sentences(self):
        """Test sentence splitting functionality."""
        text = "This is the first sentence. This is the second sentence! And this is the third?"
        sentences = self.processor._split_into_sentences(text)
        
        assert len(sentences) == 3
        assert "first sentence" in sentences[0]
        assert "second sentence" in sentences[1]
        assert "third" in sentences[2]
    
    @pytest.mark.asyncio
    async def test_create_chunks(self):
        """Test chunk creation."""
        from app.models.document import Document
        import uuid
        
        # Create a mock document
        document = Document(
            id=uuid.uuid4(),
            title="Test Document",
            filename="test.txt",
            file_path="/tmp/test.txt",
            file_size=1000,
            file_type="txt"
        )
        
        # Test content
        content = "This is a test document. " * 100  # Create content that will need chunking
        
        chunks = await self.processor._create_chunks(content, document)
        
        assert len(chunks) > 0
        assert all(chunk.document_id == document.id for chunk in chunks)
        assert all(chunk.content for chunk in chunks)
        assert all(chunk.word_count > 0 for chunk in chunks)
        assert all(chunk.chunk_index >= 0 for chunk in chunks)
    
    def test_calculate_file_hash(self, sample_text_file):
        """Test file hash calculation."""
        hash1 = self.processor.calculate_file_hash(sample_text_file)
        hash2 = self.processor.calculate_file_hash(sample_text_file)
        
        assert hash1 == hash2
        assert len(hash1) == 32  # MD5 hash length
    
    @pytest.mark.asyncio
    async def test_cleanup_file(self):
        """Test file cleanup."""
        # Create a temporary file
        with tempfile.NamedTemporaryFile(delete=False) as temp_file:
            temp_file.write(b"test content")
            temp_file_path = temp_file.name
        
        # Verify file exists
        assert os.path.exists(temp_file_path)
        
        # Clean up file
        await self.processor.cleanup_file(temp_file_path)
        
        # Verify file is deleted
        assert not os.path.exists(temp_file_path)
    
    @pytest.mark.asyncio
    async def test_process_document_integration(self, sample_text_file):
        """Test complete document processing."""
        document, chunks = await self.processor.process_document(
            file_path=sample_text_file,
            filename="test.txt",
            title="Test Document",
            description="A test document",
            metadata={"test": True}
        )
        
        # Verify document
        assert document.title == "Test Document"
        assert document.filename == "test.txt"
        assert document.description == "A test document"
        assert document.metadata["test"] is True
        assert document.status == "processed"
        assert document.word_count > 0
        assert document.character_count > 0
        
        # Verify chunks
        assert len(chunks) > 0
        assert all(chunk.document_id == document.id for chunk in chunks)
        assert all(chunk.content for chunk in chunks)
        assert sum(chunk.word_count for chunk in chunks) <= document.word_count + 100  # Allow for overlap