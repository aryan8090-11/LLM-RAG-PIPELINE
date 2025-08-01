"""Document schemas."""

from datetime import datetime
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


class DocumentBase(BaseModel):
    """Base document schema."""
    title: str = Field(..., description="Document title")
    description: Optional[str] = Field(None, description="Document description")
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Additional metadata")


class DocumentResponse(BaseModel):
    """Document response schema."""
    id: str = Field(..., description="Document ID")
    title: str = Field(..., description="Document title")
    filename: str = Field(..., description="Original filename")
    file_size: int = Field(..., description="File size in bytes")
    file_type: str = Field(..., description="File type")
    mime_type: Optional[str] = Field(None, description="MIME type")
    page_count: int = Field(0, description="Number of pages")
    word_count: int = Field(0, description="Number of words")
    character_count: int = Field(0, description="Number of characters")
    status: str = Field(..., description="Processing status")
    processing_error: Optional[str] = Field(None, description="Processing error message")
    description: Optional[str] = Field(None, description="Document description")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")
    created_at: Optional[str] = Field(None, description="Creation timestamp")
    updated_at: Optional[str] = Field(None, description="Last update timestamp")
    processed_at: Optional[str] = Field(None, description="Processing completion timestamp")
    chunk_count: int = Field(0, description="Number of chunks")
    
    class Config:
        from_attributes = True


class DocumentUploadResponse(BaseModel):
    """Document upload response schema."""
    id: str = Field(..., description="Document ID")
    message: str = Field(..., description="Upload status message")
    status: str = Field(..., description="Processing status")


class DocumentListResponse(BaseModel):
    """Document list response schema."""
    documents: List[DocumentResponse] = Field(..., description="List of documents")
    total: int = Field(..., description="Total number of documents")
    skip: int = Field(..., description="Number of documents skipped")
    limit: int = Field(..., description="Maximum number of documents returned")


class ChunkResponse(BaseModel):
    """Document chunk response schema."""
    id: str = Field(..., description="Chunk ID")
    document_id: str = Field(..., description="Document ID")
    content: str = Field(..., description="Chunk content")
    chunk_index: int = Field(..., description="Chunk index in document")
    start_page: Optional[int] = Field(None, description="Starting page number")
    end_page: Optional[int] = Field(None, description="Ending page number")
    word_count: int = Field(0, description="Number of words in chunk")
    character_count: int = Field(0, description="Number of characters in chunk")
    similarity_score: Optional[float] = Field(None, description="Similarity score (for search results)")
    created_at: Optional[str] = Field(None, description="Creation timestamp")
    
    class Config:
        from_attributes = True