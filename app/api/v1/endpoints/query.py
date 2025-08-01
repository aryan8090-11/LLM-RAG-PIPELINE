"""Query endpoints for RAG pipeline."""

import time
import hashlib
from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from loguru import logger

from app.database import get_db
from app.models.query import Query, QueryResult
from app.models.document import Document, DocumentChunk
from app.services.vector_store import vector_store
from app.services.llm_service import llm_service
from app.schemas.query import QueryRequest, QueryResponse, QueryHistoryResponse
from app.core.exceptions import ValidationError, VectorStoreError, LLMProviderError

router = APIRouter()


@router.post("", response_model=QueryResponse)
async def query_documents(
    request: QueryRequest,
    db: AsyncSession = Depends(get_db)
):
    """Query documents using RAG pipeline."""
    
    start_time = time.time()
    
    try:
        # Validate request
        if not request.query.strip():
            raise ValidationError("Query cannot be empty")
        
        # Create query hash for caching
        query_hash = hashlib.md5(request.query.encode()).hexdigest()
        
        # Create query record
        query_record = Query(
            query_text=request.query,
            query_hash=query_hash,
            llm_provider=request.llm_provider,
            llm_model="",  # Will be set after LLM call
            max_results=request.max_results,
            temperature=request.temperature,
            max_tokens=request.max_tokens,
            status="processing"
        )
        
        db.add(query_record)
        await db.flush()  # Get the ID
        
        try:
            # Step 1: Vector search for relevant chunks
            retrieval_start = time.time()
            
            search_results = await vector_store.search(
                query=request.query,
                k=request.max_results,
                score_threshold=0.1  # Minimum similarity threshold
            )
            
            retrieval_time = time.time() - retrieval_start
            
            if not search_results:
                logger.warning(f"No relevant chunks found for query: {request.query}")
            
            # Step 2: Get document information for chunks
            enhanced_results = []
            for result in search_results:
                try:
                    # Get chunk from database
                    chunk_result = await db.execute(
                        select(DocumentChunk, Document).join(Document).where(
                            DocumentChunk.id == result['chunk_id']
                        )
                    )
                    chunk_data = chunk_result.first()
                    
                    if chunk_data:
                        chunk, document = chunk_data
                        enhanced_result = {
                            **result,
                            'document_title': document.title,
                            'document_filename': document.filename,
                            'chunk_content': result['content']
                        }
                        enhanced_results.append(enhanced_result)
                        
                        # Create query result record
                        query_result = QueryResult(
                            query_id=query_record.id,
                            chunk_id=chunk.id,
                            document_id=document.id,
                            similarity_score=result['similarity_score'],
                            rank=result['rank'],
                            chunk_content=result['content'],
                            document_title=document.title,
                            start_page=chunk.start_page,
                            end_page=chunk.end_page
                        )
                        db.add(query_result)
                
                except Exception as e:
                    logger.warning(f"Error processing search result: {e}")
                    continue
            
            # Step 3: Generate response using LLM
            llm_start = time.time()
            
            llm_response = await llm_service.generate_response(
                query=request.query,
                context_chunks=enhanced_results,
                provider=request.llm_provider,
                max_tokens=request.max_tokens,
                temperature=request.temperature
            )
            
            llm_time = time.time() - llm_start
            total_time = time.time() - start_time
            
            # Update query record
            query_record.response_text = llm_response['response']
            query_record.llm_model = llm_response['model']
            query_record.retrieval_time = retrieval_time
            query_record.llm_time = llm_time
            query_record.total_time = total_time
            query_record.status = "completed"
            query_record.completed_at = datetime.utcnow()
            
            await db.commit()
            
            # Prepare response
            response = QueryResponse(
                query_id=str(query_record.id),
                query=request.query,
                response=llm_response['response'],
                llm_provider=llm_response['provider'],
                llm_model=llm_response['model'],
                retrieval_time=retrieval_time,
                llm_time=llm_time,
                total_time=total_time,
                chunks_found=len(enhanced_results),
                chunks=[
                    {
                        "chunk_id": result['chunk_id'],
                        "document_id": result['document_id'],
                        "document_title": result['document_title'],
                        "similarity_score": result['similarity_score'],
                        "rank": result['rank'],
                        "content": result['content'][:500] + "..." if len(result['content']) > 500 else result['content']
                    }
                    for result in enhanced_results
                ]
            )
            
            logger.info(f"Query processed successfully in {total_time:.3f}s")
            return response
            
        except (VectorStoreError, LLMProviderError) as e:
            # Update query record with error
            query_record.status = "failed"
            query_record.error_message = str(e)
            await db.commit()
            raise
        
        except Exception as e:
            # Update query record with error
            query_record.status = "failed"
            query_record.error_message = str(e)
            await db.commit()
            
            logger.error(f"Error processing query: {e}")
            raise HTTPException(status_code=500, detail=f"Failed to process query: {str(e)}")
    
    except ValidationError:
        raise
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Unexpected error in query endpoint: {e}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


@router.get("/history", response_model=QueryHistoryResponse)
async def get_query_history(
    skip: int = 0,
    limit: int = 50,
    status: Optional[str] = None,
    db: AsyncSession = Depends(get_db)
):
    """Get query history."""
    
    try:
        query = select(Query).order_by(desc(Query.created_at)).offset(skip).limit(limit)
        
        if status:
            query = query.where(Query.status == status)
        
        result = await db.execute(query)
        queries = result.scalars().all()
        
        # Get total count
        count_query = select(Query)
        if status:
            count_query = count_query.where(Query.status == status)
        
        count_result = await db.execute(count_query)
        total = len(count_result.scalars().all())
        
        return QueryHistoryResponse(
            queries=[
                {
                    "id": str(query.id),
                    "query": query.query_text,
                    "response": query.response_text,
                    "llm_provider": query.llm_provider,
                    "llm_model": query.llm_model,
                    "status": query.status,
                    "retrieval_time": query.retrieval_time,
                    "llm_time": query.llm_time,
                    "total_time": query.total_time,
                    "created_at": query.created_at.isoformat() if query.created_at else None,
                    "completed_at": query.completed_at.isoformat() if query.completed_at else None
                }
                for query in queries
            ],
            total=total,
            skip=skip,
            limit=limit
        )
        
    except Exception as e:
        logger.error(f"Error getting query history: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get query history: {str(e)}")


@router.get("/{query_id}")
async def get_query_details(
    query_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Get detailed information about a specific query."""
    
    try:
        # Get query with results
        query_result = await db.execute(
            select(Query).where(Query.id == query_id)
        )
        query = query_result.scalar_one_or_none()
        
        if not query:
            raise HTTPException(status_code=404, detail="Query not found")
        
        # Get query results
        results_query = await db.execute(
            select(QueryResult).where(QueryResult.query_id == query_id).order_by(QueryResult.rank)
        )
        results = results_query.scalars().all()
        
        return {
            "query": query.to_dict(),
            "results": [result.to_dict() for result in results]
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting query details {query_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get query details: {str(e)}")


@router.delete("/{query_id}")
async def delete_query(
    query_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Delete a query and its results."""
    
    try:
        # Check if query exists
        result = await db.execute(select(Query).where(Query.id == query_id))
        query = result.scalar_one_or_none()
        
        if not query:
            raise HTTPException(status_code=404, detail="Query not found")
        
        # Delete query results
        await db.execute(
            select(QueryResult).where(QueryResult.query_id == query_id)
        )
        
        # Delete query
        await db.delete(query)
        await db.commit()
        
        return {"message": "Query deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting query {query_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to delete query: {str(e)}")


@router.post("/similar")
async def find_similar_queries(
    request: QueryRequest,
    limit: int = 10,
    db: AsyncSession = Depends(get_db)
):
    """Find similar queries from history."""
    
    try:
        # Simple similarity based on query text (can be improved with embeddings)
        query_words = set(request.query.lower().split())
        
        # Get recent queries
        result = await db.execute(
            select(Query).where(Query.status == "completed").order_by(desc(Query.created_at)).limit(100)
        )
        queries = result.scalars().all()
        
        # Calculate similarity scores
        similar_queries = []
        for query in queries:
            query_words_db = set(query.query_text.lower().split())
            
            # Jaccard similarity
            intersection = len(query_words.intersection(query_words_db))
            union = len(query_words.union(query_words_db))
            
            if union > 0:
                similarity = intersection / union
                if similarity > 0.3:  # Threshold for similarity
                    similar_queries.append({
                        "id": str(query.id),
                        "query": query.query_text,
                        "response": query.response_text,
                        "similarity": similarity,
                        "created_at": query.created_at.isoformat() if query.created_at else None
                    })
        
        # Sort by similarity
        similar_queries.sort(key=lambda x: x['similarity'], reverse=True)
        
        return {
            "similar_queries": similar_queries[:limit],
            "total_found": len(similar_queries)
        }
        
    except Exception as e:
        logger.error(f"Error finding similar queries: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to find similar queries: {str(e)}")