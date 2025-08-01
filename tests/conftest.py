"""Test configuration and fixtures."""

import os
import tempfile
import pytest
import asyncio
from typing import AsyncGenerator, Generator
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker

from app.main import app
from app.database import get_db, Base
from app.config import get_settings

# Test database URL
TEST_DATABASE_URL = "sqlite+aiosqlite:///./test.db"
TEST_SYNC_DATABASE_URL = "sqlite:///./test.db"

# Create test engines
test_async_engine = create_async_engine(TEST_DATABASE_URL, echo=False)
test_sync_engine = create_engine(TEST_SYNC_DATABASE_URL, echo=False)

# Create session makers
TestAsyncSessionLocal = async_sessionmaker(
    test_async_engine,
    class_=AsyncSession,
    expire_on_commit=False
)

TestSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=test_sync_engine
)


@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="function")
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    """Create a test database session."""
    
    # Create tables
    async with test_async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    # Create session
    async with TestAsyncSessionLocal() as session:
        yield session
    
    # Drop tables
    async with test_async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest.fixture(scope="function")
def sync_db_session() -> Generator:
    """Create a synchronous test database session."""
    
    # Create tables
    Base.metadata.create_all(bind=test_sync_engine)
    
    # Create session
    session = TestSessionLocal()
    try:
        yield session
    finally:
        session.close()
    
    # Drop tables
    Base.metadata.drop_all(bind=test_sync_engine)


@pytest.fixture(scope="function")
def client(db_session: AsyncSession) -> TestClient:
    """Create a test client with database dependency override."""
    
    async def override_get_db():
        yield db_session
    
    app.dependency_overrides[get_db] = override_get_db
    
    with TestClient(app) as test_client:
        yield test_client
    
    app.dependency_overrides.clear()


@pytest.fixture(scope="function")
def temp_upload_dir() -> Generator[str, None, None]:
    """Create a temporary upload directory."""
    with tempfile.TemporaryDirectory() as temp_dir:
        yield temp_dir


@pytest.fixture(scope="function")
def sample_pdf_file() -> Generator[str, None, None]:
    """Create a sample PDF file for testing."""
    import io
    from reportlab.pdfgen import canvas
    from reportlab.lib.pagesizes import letter
    
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as temp_file:
        # Create a simple PDF
        buffer = io.BytesIO()
        p = canvas.Canvas(buffer, pagesize=letter)
        p.drawString(100, 750, "This is a test PDF document.")
        p.drawString(100, 730, "It contains some sample text for testing.")
        p.drawString(100, 710, "The RAG pipeline should be able to process this.")
        p.showPage()
        p.save()
        
        # Write to temp file
        temp_file.write(buffer.getvalue())
        temp_file.flush()
        
        yield temp_file.name
    
    # Clean up
    try:
        os.unlink(temp_file.name)
    except OSError:
        pass


@pytest.fixture(scope="function")
def sample_text_file() -> Generator[str, None, None]:
    """Create a sample text file for testing."""
    with tempfile.NamedTemporaryFile(mode='w', suffix=".txt", delete=False) as temp_file:
        temp_file.write("""This is a sample text document for testing the RAG pipeline.

The document contains multiple paragraphs with different topics.

First paragraph discusses the importance of document processing in RAG systems.
It explains how documents need to be chunked and embedded for efficient retrieval.

Second paragraph talks about vector databases and similarity search.
FAISS is a popular choice for storing and searching document embeddings.

Third paragraph covers language models and response generation.
OpenAI GPT, Google Gemini, and Anthropic Claude are popular LLM providers.

This document should be processed into multiple chunks for testing purposes.
Each chunk should be embedded and stored in the vector database.
""")
        temp_file.flush()
        
        yield temp_file.name
    
    # Clean up
    try:
        os.unlink(temp_file.name)
    except OSError:
        pass


@pytest.fixture(scope="session")
def test_settings():
    """Override settings for testing."""
    settings = get_settings()
    settings.database_url = TEST_DATABASE_URL
    settings.upload_dir = "./test_uploads"
    settings.debug = True
    settings.openai_api_key = "test-key"  # Mock API key
    return settings


@pytest.fixture(autouse=True)
def setup_test_environment(test_settings):
    """Set up test environment."""
    # Create test upload directory
    os.makedirs(test_settings.upload_dir, exist_ok=True)
    
    yield
    
    # Clean up test upload directory
    import shutil
    if os.path.exists(test_settings.upload_dir):
        shutil.rmtree(test_settings.upload_dir)
    
    # Clean up test database
    if os.path.exists("./test.db"):
        os.unlink("./test.db")


class MockLLMProvider:
    """Mock LLM provider for testing."""
    
    def __init__(self, provider_name: str):
        self.provider_name = provider_name
        self.model = f"mock-{provider_name}-model"
    
    async def generate_response(self, query: str, context_chunks: list, **kwargs) -> str:
        """Generate a mock response."""
        if context_chunks:
            return f"Mock response for '{query}' based on {len(context_chunks)} chunks."
        else:
            return f"Mock response for '{query}' with no context."
    
    async def health_check(self) -> bool:
        """Mock health check."""
        return True


@pytest.fixture
def mock_llm_service():
    """Mock LLM service for testing."""
    from app.services.llm_service import LLMService
    
    service = LLMService()
    service.providers = {
        "openai": MockLLMProvider("openai"),
        "gemini": MockLLMProvider("gemini")
    }
    
    return service


@pytest.fixture
def mock_vector_store():
    """Mock vector store for testing."""
    class MockVectorStore:
        def __init__(self):
            self.chunks = {}
            self.next_id = 0
        
        async def add_chunks(self, chunks):
            vector_ids = []
            for chunk in chunks:
                vector_id = str(self.next_id)
                self.chunks[vector_id] = {
                    'chunk_id': str(chunk.id),
                    'document_id': str(chunk.document_id),
                    'content': chunk.content,
                    'chunk_index': chunk.chunk_index
                }
                chunk.vector_id = vector_id
                vector_ids.append(vector_id)
                self.next_id += 1
            return vector_ids
        
        async def search(self, query: str, k: int = 5, score_threshold: float = 0.0):
            # Return mock search results
            results = []
            for i, (vector_id, chunk_data) in enumerate(list(self.chunks.items())[:k]):
                results.append({
                    'vector_id': vector_id,
                    'similarity_score': 0.8 - (i * 0.1),  # Decreasing scores
                    'rank': i + 1,
                    **chunk_data
                })
            return results
        
        async def remove_document_chunks(self, document_id: str):
            removed_count = 0
            to_remove = []
            for vector_id, chunk_data in self.chunks.items():
                if chunk_data['document_id'] == document_id:
                    to_remove.append(vector_id)
                    removed_count += 1
            
            for vector_id in to_remove:
                del self.chunks[vector_id]
            
            return removed_count
        
        def get_stats(self):
            return {
                'total_vectors': len(self.chunks),
                'vector_dimension': 384,
                'embedding_model': 'mock-model'
            }
        
        async def health_check(self):
            return True
    
    return MockVectorStore()