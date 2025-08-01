"""Query models."""

from datetime import datetime
from typing import Optional, Dict, Any, List
from sqlalchemy import Column, Integer, String, Text, DateTime, JSON, ForeignKey, Float, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID
import uuid

from app.database import Base


class Query(Base):
    """Query model."""
    
    __tablename__ = "queries"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Query content
    query_text = Column(Text, nullable=False)
    query_hash = Column(String(64), nullable=True)  # For caching
    
    # Response
    response_text = Column(Text, nullable=True)
    
    # Configuration
    llm_provider = Column(String(50), nullable=False)
    llm_model = Column(String(100), nullable=False)
    max_results = Column(Integer, default=5)
    temperature = Column(Float, default=0.7)
    max_tokens = Column(Integer, default=1000)
    
    # Performance metrics
    retrieval_time = Column(Float, nullable=True)  # seconds
    llm_time = Column(Float, nullable=True)  # seconds
    total_time = Column(Float, nullable=True)  # seconds
    
    # Status
    status = Column(String(50), default="pending")  # pending, processing, completed, failed
    error_message = Column(Text, nullable=True)
    
    # Metadata
    metadata = Column(JSON, default=dict)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)
    
    # User association (optional)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    
    # Relationships
    results = relationship("QueryResult", back_populates="query", cascade="all, delete-orphan")
    user = relationship("User", back_populates="queries")
    
    def __repr__(self):
        return f"<Query(id={self.id}, status='{self.status}', provider='{self.llm_provider}')>"
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "id": str(self.id),
            "query_text": self.query_text,
            "response_text": self.response_text,
            "llm_provider": self.llm_provider,
            "llm_model": self.llm_model,
            "max_results": self.max_results,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "retrieval_time": self.retrieval_time,
            "llm_time": self.llm_time,
            "total_time": self.total_time,
            "status": self.status,
            "error_message": self.error_message,
            "metadata": self.metadata,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "user_id": str(self.user_id) if self.user_id else None,
            "results": [result.to_dict() for result in self.results] if self.results else []
        }


class QueryResult(Base):
    """Query result model for retrieved chunks."""
    
    __tablename__ = "query_results"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    query_id = Column(UUID(as_uuid=True), ForeignKey("queries.id"), nullable=False)
    
    # Retrieved chunk information
    chunk_id = Column(UUID(as_uuid=True), ForeignKey("document_chunks.id"), nullable=False)
    document_id = Column(UUID(as_uuid=True), ForeignKey("documents.id"), nullable=False)
    
    # Relevance metrics
    similarity_score = Column(Float, nullable=False)
    rank = Column(Integer, nullable=False)
    
    # Content (denormalized for performance)
    chunk_content = Column(Text, nullable=False)
    document_title = Column(String(255), nullable=False)
    
    # Position information
    start_page = Column(Integer, nullable=True)
    end_page = Column(Integer, nullable=True)
    
    # Metadata
    metadata = Column(JSON, default=dict)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    query = relationship("Query", back_populates="results")
    chunk = relationship("DocumentChunk")
    document = relationship("Document")
    
    def __repr__(self):
        return f"<QueryResult(id={self.id}, query_id={self.query_id}, rank={self.rank}, score={self.similarity_score})>"
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "id": str(self.id),
            "query_id": str(self.query_id),
            "chunk_id": str(self.chunk_id),
            "document_id": str(self.document_id),
            "similarity_score": self.similarity_score,
            "rank": self.rank,
            "chunk_content": self.chunk_content,
            "document_title": self.document_title,
            "start_page": self.start_page,
            "end_page": self.end_page,
            "metadata": self.metadata,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }