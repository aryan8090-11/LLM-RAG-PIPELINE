"""Integration tests for API endpoints."""

import pytest
import json
import io
from fastapi.testclient import TestClient
from unittest.mock import patch

from app.main import app


class TestDocumentAPI:
    """Test document management API endpoints."""
    
    def test_upload_document_success(self, client: TestClient, sample_text_file):
        """Test successful document upload."""
        with open(sample_text_file, 'rb') as f:
            response = client.post(
                "/api/v1/documents/upload",
                files={"file": ("test.txt", f, "text/plain")},
                data={
                    "title": "Test Document",
                    "description": "A test document",
                    "metadata": json.dumps({"test": True})
                }
            )
        
        assert response.status_code == 200
        data = response.json()
        assert "id" in data
        assert data["message"] == "Document uploaded successfully and is being processed"
        assert data["status"] == "processing"
    
    def test_upload_document_no_file(self, client: TestClient):
        """Test document upload without file."""
        response = client.post(
            "/api/v1/documents/upload",
            data={"title": "Test Document"}
        )
        
        assert response.status_code == 422  # Validation error
    
    def test_upload_document_invalid_metadata(self, client: TestClient, sample_text_file):
        """Test document upload with invalid metadata JSON."""
        with open(sample_text_file, 'rb') as f:
            response = client.post(
                "/api/v1/documents/upload",
                files={"file": ("test.txt", f, "text/plain")},
                data={
                    "title": "Test Document",
                    "metadata": "invalid json"
                }
            )
        
        assert response.status_code == 400
        assert "Invalid metadata JSON" in response.json()["detail"]
    
    def test_list_documents_empty(self, client: TestClient):
        """Test listing documents when none exist."""
        response = client.get("/api/v1/documents")
        
        assert response.status_code == 200
        data = response.json()
        assert data["documents"] == []
        assert data["total"] == 0
    
    def test_get_document_not_found(self, client: TestClient):
        """Test getting a non-existent document."""
        response = client.get("/api/v1/documents/nonexistent-id")
        
        assert response.status_code == 404
        assert "Document not found" in response.json()["message"]
    
    def test_delete_document_not_found(self, client: TestClient):
        """Test deleting a non-existent document."""
        response = client.delete("/api/v1/documents/nonexistent-id")
        
        assert response.status_code == 404
        assert "Document not found" in response.json()["message"]


class TestQueryAPI:
    """Test query API endpoints."""
    
    @patch('app.services.vector_store.vector_store')
    @patch('app.services.llm_service.llm_service')
    def test_query_success(self, mock_llm_service, mock_vector_store, client: TestClient):
        """Test successful query processing."""
        # Mock vector store search
        mock_vector_store.search.return_value = [
            {
                'chunk_id': 'chunk-1',
                'document_id': 'doc-1',
                'content': 'This is test content',
                'similarity_score': 0.9,
                'rank': 1
            }
        ]
        
        # Mock LLM service response
        mock_llm_service.generate_response.return_value = {
            'response': 'This is a test response',
            'provider': 'openai',
            'model': 'gpt-3.5-turbo',
            'llm_time': 0.5
        }
        
        response = client.post(
            "/api/v1/query",
            json={
                "query": "What is this about?",
                "max_results": 5,
                "llm_provider": "openai"
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "query_id" in data
        assert data["query"] == "What is this about?"
        assert data["response"] == "This is a test response"
        assert data["llm_provider"] == "openai"
        assert "total_time" in data
    
    def test_query_empty_query(self, client: TestClient):
        """Test query with empty query string."""
        response = client.post(
            "/api/v1/query",
            json={"query": ""}
        )
        
        assert response.status_code == 400
        assert "Query cannot be empty" in response.json()["message"]
    
    def test_query_invalid_max_results(self, client: TestClient):
        """Test query with invalid max_results."""
        response = client.post(
            "/api/v1/query",
            json={
                "query": "Test query",
                "max_results": 0
            }
        )
        
        assert response.status_code == 422  # Validation error
    
    def test_get_query_history_empty(self, client: TestClient):
        """Test getting query history when none exist."""
        response = client.get("/api/v1/query/history")
        
        assert response.status_code == 200
        data = response.json()
        assert data["queries"] == []
        assert data["total"] == 0
    
    def test_get_query_details_not_found(self, client: TestClient):
        """Test getting details for non-existent query."""
        response = client.get("/api/v1/query/nonexistent-id")
        
        assert response.status_code == 404
        assert "Query not found" in response.json()["detail"]


class TestStatusAPI:
    """Test status and health check endpoints."""
    
    @patch('app.services.vector_store.vector_store')
    @patch('app.services.llm_service.llm_service')
    def test_system_status(self, mock_llm_service, mock_vector_store, client: TestClient):
        """Test system status endpoint."""
        # Mock vector store
        mock_vector_store.get_stats.return_value = {
            'total_vectors': 0,
            'vector_dimension': 384
        }
        mock_vector_store.health_check.return_value = True
        
        # Mock LLM service
        mock_llm_service.health_check.return_value = {'openai': True}
        
        response = client.get("/api/v1/status")
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "database" in data
        assert "vector_store" in data
        assert "llm_providers" in data
    
    @patch('app.services.vector_store.vector_store')
    @patch('app.services.llm_service.llm_service')
    def test_health_check(self, mock_llm_service, mock_vector_store, client: TestClient):
        """Test health check endpoint."""
        # Mock healthy services
        mock_vector_store.health_check.return_value = True
        mock_llm_service.health_check.return_value = {'openai': True}
        
        response = client.get("/api/v1/status/health")
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert data["components"]["vector_store"] == "healthy"
        assert data["components"]["llm_providers"] == "healthy"
    
    @patch('app.services.vector_store.vector_store')
    @patch('app.services.llm_service.llm_service')
    def test_health_check_unhealthy(self, mock_llm_service, mock_vector_store, client: TestClient):
        """Test health check when services are unhealthy."""
        # Mock unhealthy services
        mock_vector_store.health_check.return_value = False
        mock_llm_service.health_check.return_value = {'openai': False}
        
        response = client.get("/api/v1/status/health")
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "unhealthy"
        assert data["components"]["vector_store"] == "unhealthy"
        assert data["components"]["llm_providers"] == "unhealthy"
    
    def test_get_metrics(self, client: TestClient):
        """Test metrics endpoint."""
        response = client.get("/api/v1/status/metrics")
        
        assert response.status_code == 200
        data = response.json()
        assert "documents" in data
        assert "queries" in data
        assert "performance" in data
    
    @patch('app.services.llm_service.llm_service')
    def test_get_provider_info(self, mock_llm_service, client: TestClient):
        """Test provider info endpoint."""
        mock_llm_service.get_provider_info.return_value = {
            'openai': {'name': 'openai', 'model': 'gpt-3.5-turbo', 'available': True}
        }
        mock_llm_service.health_check.return_value = {'openai': True}
        
        response = client.get("/api/v1/status/providers")
        
        assert response.status_code == 200
        data = response.json()
        assert "providers" in data
        assert "default" in data
        assert "available_count" in data


class TestRootEndpoints:
    """Test root application endpoints."""
    
    def test_root_endpoint(self, client: TestClient):
        """Test root endpoint."""
        response = client.get("/")
        
        assert response.status_code == 200
        data = response.json()
        assert data["message"] == "RAG Pipeline API"
        assert "version" in data
        assert "docs" in data
    
    def test_health_endpoint(self, client: TestClient):
        """Test health endpoint."""
        response = client.get("/health")
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "version" in data