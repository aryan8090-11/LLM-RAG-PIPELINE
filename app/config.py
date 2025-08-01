"""Configuration settings for the RAG pipeline application."""

import os
from typing import List, Optional
from pydantic import BaseSettings, validator
from pathlib import Path


class Settings(BaseSettings):
    """Application settings."""
    
    # Environment
    environment: str = "development"
    debug: bool = True
    log_level: str = "INFO"
    secret_key: str = "change-me-in-production"
    
    # API Configuration
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    api_prefix: str = "/api/v1"
    
    # Database Configuration
    database_url: str = "postgresql://raguser:ragpassword@localhost:5432/ragdb"
    database_pool_size: int = 10
    database_max_overflow: int = 20
    
    # Redis Configuration
    redis_url: str = "redis://localhost:6379/0"
    
    # Vector Database Configuration
    vector_db_type: str = "faiss"
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    vector_dimension: int = 384
    chunk_size: int = 1000
    chunk_overlap: int = 200
    max_documents: int = 20
    max_pages_per_document: int = 1000
    
    # LLM Provider Configuration
    default_llm_provider: str = "openai"
    
    # OpenAI Configuration
    openai_api_key: Optional[str] = None
    openai_model: str = "gpt-3.5-turbo"
    openai_max_tokens: int = 1000
    openai_temperature: float = 0.7
    
    # Gemini Configuration
    gemini_api_key: Optional[str] = None
    gemini_model: str = "gemini-pro"
    gemini_max_tokens: int = 1000
    gemini_temperature: float = 0.7
    
    # Anthropic Configuration
    anthropic_api_key: Optional[str] = None
    anthropic_model: str = "claude-3-sonnet-20240229"
    anthropic_max_tokens: int = 1000
    
    # Custom LLM Configuration
    custom_llm_url: Optional[str] = None
    custom_llm_key: Optional[str] = None
    custom_llm_model: str = "custom-model"
    
    # File Storage Configuration
    upload_dir: str = "./uploads"
    max_file_size: str = "100MB"
    allowed_extensions: List[str] = ["pdf", "docx", "txt", "md"]
    
    # AWS S3 Configuration
    aws_access_key_id: Optional[str] = None
    aws_secret_access_key: Optional[str] = None
    aws_s3_bucket: Optional[str] = None
    aws_region: str = "us-east-1"
    
    # Security Configuration
    allowed_hosts: List[str] = ["localhost", "127.0.0.1", "0.0.0.0"]
    cors_origins: List[str] = ["http://localhost:3000", "http://localhost:8080"]
    jwt_secret_key: str = "change-me-in-production"
    jwt_algorithm: str = "HS256"
    jwt_expiration_hours: int = 24
    
    # Rate Limiting
    rate_limit_requests: int = 100
    rate_limit_window: int = 3600
    
    # Monitoring
    enable_metrics: bool = True
    metrics_port: int = 9090
    
    # Celery Configuration
    celery_broker_url: str = "redis://localhost:6379/1"
    celery_result_backend: str = "redis://localhost:6379/2"
    
    @validator("upload_dir")
    def create_upload_dir(cls, v):
        """Create upload directory if it doesn't exist."""
        Path(v).mkdir(parents=True, exist_ok=True)
        return v
    
    @validator("max_file_size")
    def parse_file_size(cls, v):
        """Parse file size string to bytes."""
        if isinstance(v, str):
            size_map = {"KB": 1024, "MB": 1024**2, "GB": 1024**3}
            for unit, multiplier in size_map.items():
                if v.upper().endswith(unit):
                    return int(v[:-2]) * multiplier
            return int(v)
        return v
    
    @validator("cors_origins", pre=True)
    def parse_cors_origins(cls, v):
        """Parse CORS origins from string or list."""
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",")]
        return v
    
    @validator("allowed_hosts", pre=True)
    def parse_allowed_hosts(cls, v):
        """Parse allowed hosts from string or list."""
        if isinstance(v, str):
            return [host.strip() for host in v.split(",")]
        return v
    
    @validator("allowed_extensions", pre=True)
    def parse_allowed_extensions(cls, v):
        """Parse allowed extensions from string or list."""
        if isinstance(v, str):
            return [ext.strip().lower() for ext in v.split(",")]
        return [ext.lower() for ext in v]
    
    class Config:
        env_file = ".env"
        case_sensitive = False


# Global settings instance
settings = Settings()


def get_settings() -> Settings:
    """Get application settings."""
    return settings