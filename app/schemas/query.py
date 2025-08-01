"""Query schemas."""

from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, validator


class QueryRequest(BaseModel):
    """Query request schema."""
    query: str = Field(..., min_length=1, max_length=1000, description="The question to ask")
    max_results: int = Field(5, ge=1, le=20, description="Maximum number of chunks to retrieve")
    llm_provider: Optional[str] = Field(None, description="LLM provider to use (openai, gemini, anthropic, custom)")
    temperature: float = Field(0.7, ge=0.0, le=2.0, description="LLM temperature for response generation")
    max_tokens: int = Field(1000, ge=50, le=4000, description="Maximum tokens for LLM response")
    
    @validator('query')
    def validate_query(cls, v):
        if not v.strip():
            raise ValueError('Query cannot be empty or whitespace only')
        return v.strip()


class ChunkResult(BaseModel):
    """Chunk result in query response."""
    chunk_id: str = Field(..., description="Chunk ID")
    document_id: str = Field(..., description="Document ID")
    document_title: str = Field(..., description="Document title")
    similarity_score: float = Field(..., description="Similarity score")
    rank: int = Field(..., description="Rank in search results")
    content: str = Field(..., description="Chunk content (may be truncated)")


class QueryResponse(BaseModel):
    """Query response schema."""
    query_id: str = Field(..., description="Query ID")
    query: str = Field(..., description="Original query")
    response: str = Field(..., description="Generated response")
    llm_provider: str = Field(..., description="LLM provider used")
    llm_model: str = Field(..., description="LLM model used")
    retrieval_time: float = Field(..., description="Time spent on retrieval (seconds)")
    llm_time: float = Field(..., description="Time spent on LLM generation (seconds)")
    total_time: float = Field(..., description="Total processing time (seconds)")
    chunks_found: int = Field(..., description="Number of relevant chunks found")
    chunks: List[ChunkResult] = Field(..., description="Retrieved chunks")


class QueryHistoryItem(BaseModel):
    """Query history item schema."""
    id: str = Field(..., description="Query ID")
    query: str = Field(..., description="Query text")
    response: Optional[str] = Field(None, description="Generated response")
    llm_provider: str = Field(..., description="LLM provider used")
    llm_model: Optional[str] = Field(None, description="LLM model used")
    status: str = Field(..., description="Query status")
    retrieval_time: Optional[float] = Field(None, description="Retrieval time (seconds)")
    llm_time: Optional[float] = Field(None, description="LLM time (seconds)")
    total_time: Optional[float] = Field(None, description="Total time (seconds)")
    created_at: Optional[str] = Field(None, description="Creation timestamp")
    completed_at: Optional[str] = Field(None, description="Completion timestamp")


class QueryHistoryResponse(BaseModel):
    """Query history response schema."""
    queries: List[QueryHistoryItem] = Field(..., description="List of queries")
    total: int = Field(..., description="Total number of queries")
    skip: int = Field(..., description="Number of queries skipped")
    limit: int = Field(..., description="Maximum number of queries returned")


class SimilarQuery(BaseModel):
    """Similar query schema."""
    id: str = Field(..., description="Query ID")
    query: str = Field(..., description="Query text")
    response: Optional[str] = Field(None, description="Generated response")
    similarity: float = Field(..., description="Similarity score")
    created_at: Optional[str] = Field(None, description="Creation timestamp")


class SimilarQueriesResponse(BaseModel):
    """Similar queries response schema."""
    similar_queries: List[SimilarQuery] = Field(..., description="List of similar queries")
    total_found: int = Field(..., description="Total number of similar queries found")