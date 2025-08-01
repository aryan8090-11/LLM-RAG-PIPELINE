"""Main API router."""

from fastapi import APIRouter
from app.api.v1.endpoints import documents, query, status

api_router = APIRouter()

# Include endpoint routers
api_router.include_router(documents.router, prefix="/documents", tags=["documents"])
api_router.include_router(query.router, prefix="/query", tags=["query"])
api_router.include_router(status.router, prefix="/status", tags=["status"])