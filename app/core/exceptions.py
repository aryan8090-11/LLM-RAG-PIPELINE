"""Custom exceptions for the RAG pipeline."""

from typing import Optional, Dict, Any


class RAGException(Exception):
    """Base exception for RAG pipeline."""
    
    def __init__(
        self,
        message: str,
        status_code: int = 500,
        error_type: str = "internal_error",
        details: Optional[Dict[str, Any]] = None
    ):
        self.message = message
        self.status_code = status_code
        self.error_type = error_type
        self.details = details or {}
        super().__init__(self.message)


class DocumentProcessingError(RAGException):
    """Exception raised during document processing."""
    
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(
            message=message,
            status_code=422,
            error_type="document_processing_error",
            details=details
        )


class VectorStoreError(RAGException):
    """Exception raised during vector store operations."""
    
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(
            message=message,
            status_code=500,
            error_type="vector_store_error",
            details=details
        )


class LLMProviderError(RAGException):
    """Exception raised during LLM API calls."""
    
    def __init__(self, message: str, provider: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(
            message=message,
            status_code=502,
            error_type="llm_provider_error",
            details={**(details or {}), "provider": provider}
        )


class ValidationError(RAGException):
    """Exception raised for validation errors."""
    
    def __init__(self, message: str, field: Optional[str] = None, details: Optional[Dict[str, Any]] = None):
        super().__init__(
            message=message,
            status_code=400,
            error_type="validation_error",
            details={**(details or {}), "field": field} if field else details
        )


class NotFoundError(RAGException):
    """Exception raised when a resource is not found."""
    
    def __init__(self, message: str, resource_type: str, resource_id: Optional[str] = None):
        super().__init__(
            message=message,
            status_code=404,
            error_type="not_found_error",
            details={"resource_type": resource_type, "resource_id": resource_id}
        )


class AuthenticationError(RAGException):
    """Exception raised for authentication errors."""
    
    def __init__(self, message: str = "Authentication required"):
        super().__init__(
            message=message,
            status_code=401,
            error_type="authentication_error"
        )


class AuthorizationError(RAGException):
    """Exception raised for authorization errors."""
    
    def __init__(self, message: str = "Insufficient permissions"):
        super().__init__(
            message=message,
            status_code=403,
            error_type="authorization_error"
        )


class RateLimitError(RAGException):
    """Exception raised when rate limit is exceeded."""
    
    def __init__(self, message: str = "Rate limit exceeded"):
        super().__init__(
            message=message,
            status_code=429,
            error_type="rate_limit_error"
        )


class ConfigurationError(RAGException):
    """Exception raised for configuration errors."""
    
    def __init__(self, message: str, config_key: Optional[str] = None):
        super().__init__(
            message=message,
            status_code=500,
            error_type="configuration_error",
            details={"config_key": config_key} if config_key else None
        )