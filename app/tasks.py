"""Celery background tasks."""

import os
from datetime import datetime, timedelta
from celery import current_task
from loguru import logger
from sqlalchemy import create_engine, select, delete
from sqlalchemy.orm import sessionmaker

from app.celery_app import celery_app
from app.config import get_settings
from app.models.document import Document, DocumentChunk
from app.models.query import Query, QueryResult
from app.services.document_processor import document_processor
from app.services.vector_store import vector_store

settings = get_settings()

# Create sync database session for Celery tasks
engine = create_engine(settings.database_url)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@celery_app.task(bind=True)
def process_document_task(
    self,
    file_path: str,
    filename: str,
    document_id: str,
    title: str = None,
    description: str = None,
    metadata: dict = None
):
    """Background task for document processing."""
    
    db = SessionLocal()
    
    try:
        # Update task status
        current_task.update_state(
            state="PROCESSING",
            meta={"status": "Starting document processing", "progress": 0}
        )
        
        # Get document from database
        document = db.execute(select(Document).where(Document.id == document_id)).scalar_one_or_none()
        
        if not document:
            raise Exception(f"Document {document_id} not found")
        
        # Update status
        document.status = "processing"
        db.commit()
        
        # Process document
        current_task.update_state(
            state="PROCESSING",
            meta={"status": "Extracting text content", "progress": 25}
        )
        
        document_obj, chunks = document_processor.process_document(
            file_path=file_path,
            filename=filename,
            title=title,
            description=description,
            metadata=metadata or {}
        )
        
        # Update document with processing results
        document.page_count = document_obj.page_count
        document.word_count = document_obj.word_count
        document.character_count = document_obj.character_count
        document.status = "processed"
        document.processed_at = datetime.utcnow()
        
        current_task.update_state(
            state="PROCESSING",
            meta={"status": "Creating embeddings", "progress": 50}
        )
        
        # Add chunks to vector store
        if chunks:
            # Set document_id for chunks
            for chunk in chunks:
                chunk.document_id = document_id
            
            vector_store.add_chunks(chunks)
            
            # Save chunks to database
            for chunk in chunks:
                db.add(chunk)
        
        current_task.update_state(
            state="PROCESSING",
            meta={"status": "Finalizing", "progress": 90}
        )
        
        db.commit()
        
        # Clean up uploaded file
        document_processor.cleanup_file(file_path)
        
        logger.info(f"Successfully processed document {filename} with {len(chunks)} chunks")
        
        return {
            "status": "completed",
            "document_id": document_id,
            "chunks_created": len(chunks),
            "message": f"Document processed successfully with {len(chunks)} chunks"
        }
        
    except Exception as e:
        logger.error(f"Error processing document {filename}: {e}")
        
        # Update document status to failed
        try:
            document = db.execute(select(Document).where(Document.id == document_id)).scalar_one_or_none()
            if document:
                document.status = "failed"
                document.processing_error = str(e)
                db.commit()
        except Exception as db_error:
            logger.error(f"Error updating document status: {db_error}")
        
        # Clean up file
        document_processor.cleanup_file(file_path)
        
        raise
    
    finally:
        db.close()


@celery_app.task
def cleanup_failed_documents():
    """Clean up failed documents and orphaned files."""
    
    db = SessionLocal()
    
    try:
        # Find documents that have been in processing state for too long
        cutoff_time = datetime.utcnow() - timedelta(hours=2)
        
        stale_docs = db.execute(
            select(Document).where(
                Document.status == "processing",
                Document.created_at < cutoff_time
            )
        ).scalars().all()
        
        for doc in stale_docs:
            logger.warning(f"Marking stale document as failed: {doc.id}")
            doc.status = "failed"
            doc.processing_error = "Processing timeout"
        
        # Find failed documents older than 7 days
        old_failed_cutoff = datetime.utcnow() - timedelta(days=7)
        
        old_failed_docs = db.execute(
            select(Document).where(
                Document.status == "failed",
                Document.created_at < old_failed_cutoff
            )
        ).scalars().all()
        
        for doc in old_failed_docs:
            logger.info(f"Cleaning up old failed document: {doc.id}")
            
            # Remove chunks from vector store
            try:
                vector_store.remove_document_chunks(str(doc.id))
            except Exception as e:
                logger.warning(f"Error removing chunks from vector store: {e}")
            
            # Delete chunks from database
            db.execute(delete(DocumentChunk).where(DocumentChunk.document_id == doc.id))
            
            # Delete file
            if os.path.exists(doc.file_path):
                try:
                    os.remove(doc.file_path)
                except Exception as e:
                    logger.warning(f"Error deleting file {doc.file_path}: {e}")
            
            # Delete document
            db.delete(doc)
        
        db.commit()
        
        return {
            "stale_documents_marked": len(stale_docs),
            "old_failed_documents_cleaned": len(old_failed_docs)
        }
        
    except Exception as e:
        logger.error(f"Error in cleanup task: {e}")
        raise
    
    finally:
        db.close()


@celery_app.task
def cleanup_old_queries():
    """Clean up old query records."""
    
    db = SessionLocal()
    
    try:
        # Delete queries older than 30 days
        cutoff_time = datetime.utcnow() - timedelta(days=30)
        
        old_queries = db.execute(
            select(Query).where(Query.created_at < cutoff_time)
        ).scalars().all()
        
        for query in old_queries:
            # Delete query results first (foreign key constraint)
            db.execute(delete(QueryResult).where(QueryResult.query_id == query.id))
            db.delete(query)
        
        db.commit()
        
        logger.info(f"Cleaned up {len(old_queries)} old queries")
        
        return {"queries_cleaned": len(old_queries)}
        
    except Exception as e:
        logger.error(f"Error cleaning up old queries: {e}")
        raise
    
    finally:
        db.close()


@celery_app.task
def update_vector_store_stats():
    """Update vector store statistics."""
    
    try:
        stats = vector_store.get_stats()
        logger.info(f"Vector store stats: {stats}")
        
        # Could store these stats in Redis or database for monitoring
        return stats
        
    except Exception as e:
        logger.error(f"Error updating vector store stats: {e}")
        raise


@celery_app.task
def reindex_vector_store():
    """Rebuild the entire vector store index."""
    
    db = SessionLocal()
    
    try:
        # Get all processed documents
        documents = db.execute(
            select(Document).where(Document.status == "processed")
        ).scalars().all()
        
        # Get all chunks
        all_chunks = []
        for doc in documents:
            chunks = db.execute(
                select(DocumentChunk).where(DocumentChunk.document_id == doc.id)
            ).scalars().all()
            all_chunks.extend(chunks)
        
        if not all_chunks:
            return {"message": "No chunks to reindex"}
        
        # Rebuild vector store
        vector_store._create_new_index()
        vector_store.add_chunks(all_chunks)
        
        logger.info(f"Reindexed vector store with {len(all_chunks)} chunks")
        
        return {
            "message": "Vector store reindexed successfully",
            "chunks_reindexed": len(all_chunks)
        }
        
    except Exception as e:
        logger.error(f"Error reindexing vector store: {e}")
        raise
    
    finally:
        db.close()


@celery_app.task
def health_check_providers():
    """Check health of all LLM providers."""
    
    try:
        from app.services.llm_service import llm_service
        
        health_status = llm_service.health_check()
        
        logger.info(f"LLM provider health check: {health_status}")
        
        return health_status
        
    except Exception as e:
        logger.error(f"Error checking provider health: {e}")
        raise