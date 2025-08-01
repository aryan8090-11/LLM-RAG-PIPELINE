"""Status and health check endpoints."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from loguru import logger

from app.database import get_db
from app.models.document import Document, DocumentChunk
from app.models.query import Query
from app.services.vector_store import vector_store
from app.services.llm_service import llm_service
from app.config import get_settings

settings = get_settings()
router = APIRouter()


@router.get("")
async def get_system_status(db: AsyncSession = Depends(get_db)):
    """Get comprehensive system status."""
    
    try:
        # Database statistics
        documents_result = await db.execute(select(func.count(Document.id)))
        total_documents = documents_result.scalar()
        
        processed_docs_result = await db.execute(
            select(func.count(Document.id)).where(Document.status == "processed")
        )
        processed_documents = processed_docs_result.scalar()
        
        chunks_result = await db.execute(select(func.count(DocumentChunk.id)))
        total_chunks = chunks_result.scalar()
        
        queries_result = await db.execute(select(func.count(Query.id)))
        total_queries = queries_result.scalar()
        
        completed_queries_result = await db.execute(
            select(func.count(Query.id)).where(Query.status == "completed")
        )
        completed_queries = completed_queries_result.scalar()
        
        # Vector store statistics
        vector_stats = vector_store.get_stats()
        
        # LLM provider health
        llm_health = await llm_service.health_check()
        
        # System health checks
        vector_health = await vector_store.health_check()
        
        return {
            "status": "healthy",
            "timestamp": "2024-01-01T00:00:00Z",  # Will be replaced with actual timestamp
            "database": {
                "status": "connected",
                "documents": {
                    "total": total_documents,
                    "processed": processed_documents,
                    "processing": total_documents - processed_documents
                },
                "chunks": {
                    "total": total_chunks
                },
                "queries": {
                    "total": total_queries,
                    "completed": completed_queries,
                    "success_rate": (completed_queries / total_queries * 100) if total_queries > 0 else 0
                }
            },
            "vector_store": {
                "status": "healthy" if vector_health else "unhealthy",
                "stats": vector_stats
            },
            "llm_providers": {
                "available": list(llm_health.keys()),
                "health": llm_health,
                "default": settings.default_llm_provider
            },
            "configuration": {
                "max_documents": settings.max_documents,
                "max_pages_per_document": settings.max_pages_per_document,
                "chunk_size": settings.chunk_size,
                "chunk_overlap": settings.chunk_overlap,
                "embedding_model": settings.embedding_model
            }
        }
        
    except Exception as e:
        logger.error(f"Error getting system status: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get system status: {str(e)}")


@router.get("/health")
async def health_check():
    """Simple health check endpoint."""
    
    try:
        # Basic health checks
        vector_health = await vector_store.health_check()
        llm_health = await llm_service.health_check()
        
        # Check if at least one LLM provider is healthy
        llm_available = any(llm_health.values())
        
        overall_health = vector_health and llm_available
        
        return {
            "status": "healthy" if overall_health else "unhealthy",
            "components": {
                "vector_store": "healthy" if vector_health else "unhealthy",
                "llm_providers": "healthy" if llm_available else "unhealthy"
            }
        }
        
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return {
            "status": "unhealthy",
            "error": str(e)
        }


@router.get("/metrics")
async def get_metrics(db: AsyncSession = Depends(get_db)):
    """Get system metrics for monitoring."""
    
    try:
        # Document metrics
        doc_status_result = await db.execute(
            select(Document.status, func.count(Document.id)).group_by(Document.status)
        )
        doc_status_counts = {status: count for status, count in doc_status_result.all()}
        
        # Query metrics
        query_status_result = await db.execute(
            select(Query.status, func.count(Query.id)).group_by(Query.status)
        )
        query_status_counts = {status: count for status, count in query_status_result.all()}
        
        # Performance metrics
        avg_retrieval_time_result = await db.execute(
            select(func.avg(Query.retrieval_time)).where(Query.retrieval_time.isnot(None))
        )
        avg_retrieval_time = avg_retrieval_time_result.scalar() or 0
        
        avg_llm_time_result = await db.execute(
            select(func.avg(Query.llm_time)).where(Query.llm_time.isnot(None))
        )
        avg_llm_time = avg_llm_time_result.scalar() or 0
        
        avg_total_time_result = await db.execute(
            select(func.avg(Query.total_time)).where(Query.total_time.isnot(None))
        )
        avg_total_time = avg_total_time_result.scalar() or 0
        
        # LLM provider usage
        provider_usage_result = await db.execute(
            select(Query.llm_provider, func.count(Query.id)).group_by(Query.llm_provider)
        )
        provider_usage = {provider: count for provider, count in provider_usage_result.all()}
        
        return {
            "documents": {
                "status_counts": doc_status_counts,
                "total": sum(doc_status_counts.values())
            },
            "queries": {
                "status_counts": query_status_counts,
                "total": sum(query_status_counts.values()),
                "provider_usage": provider_usage
            },
            "performance": {
                "avg_retrieval_time": float(avg_retrieval_time),
                "avg_llm_time": float(avg_llm_time),
                "avg_total_time": float(avg_total_time)
            },
            "vector_store": vector_store.get_stats()
        }
        
    except Exception as e:
        logger.error(f"Error getting metrics: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get metrics: {str(e)}")


@router.get("/providers")
async def get_provider_info():
    """Get information about available LLM providers."""
    
    try:
        provider_info = llm_service.get_provider_info()
        health_status = await llm_service.health_check()
        
        # Combine info with health status
        for provider_name in provider_info:
            provider_info[provider_name]["healthy"] = health_status.get(provider_name, False)
        
        return {
            "providers": provider_info,
            "default": settings.default_llm_provider,
            "available_count": len([p for p in provider_info.values() if p.get("healthy", False)])
        }
        
    except Exception as e:
        logger.error(f"Error getting provider info: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get provider info: {str(e)}")


@router.post("/providers/{provider_name}/test")
async def test_provider(provider_name: str):
    """Test a specific LLM provider."""
    
    try:
        health_status = await llm_service.health_check(provider_name)
        
        if provider_name not in health_status:
            raise HTTPException(status_code=404, detail="Provider not found")
        
        is_healthy = health_status[provider_name]
        
        if is_healthy:
            # Try a simple generation test
            try:
                response = await llm_service.generate_response(
                    query="Hello, this is a test.",
                    context_chunks=[],
                    provider=provider_name,
                    max_tokens=10,
                    temperature=0.1
                )
                
                return {
                    "provider": provider_name,
                    "status": "healthy",
                    "test_response": response["response"][:100] + "..." if len(response["response"]) > 100 else response["response"],
                    "response_time": response.get("llm_time", 0)
                }
                
            except Exception as e:
                return {
                    "provider": provider_name,
                    "status": "unhealthy",
                    "error": str(e)
                }
        else:
            return {
                "provider": provider_name,
                "status": "unhealthy",
                "error": "Provider health check failed"
            }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error testing provider {provider_name}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to test provider: {str(e)}")