"""Document management endpoints."""

import os
import uuid
from typing import List, Optional
from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from loguru import logger

from app.database import get_db
from app.models.document import Document, DocumentChunk
from app.services.document_processor import document_processor
from app.services.vector_store import vector_store
from app.config import get_settings
from app.core.exceptions import DocumentProcessingError, ValidationError, NotFoundError
from app.schemas.document import DocumentResponse, DocumentListResponse, DocumentUploadResponse

settings = get_settings()
router = APIRouter()


async def process_document_background(
    file_path: str,
    filename: str,
    title: Optional[str],
    description: Optional[str],
    metadata: dict,
    document_id: str,
    db: AsyncSession
):
    """Background task for document processing."""
    try:
        # Process document
        document_obj, chunks = await document_processor.process_document(
            file_path=file_path,
            filename=filename,
            title=title,
            description=description,
            metadata=metadata
        )
        
        # Set the document ID
        document_obj.id = uuid.UUID(document_id)
        
        # Save document to database
        db.add(document_obj)
        await db.flush()
        
        # Add chunks to vector store
        if chunks:
            await vector_store.add_chunks(chunks)
            
            # Save chunks to database
            for chunk in chunks:
                db.add(chunk)
        
        await db.commit()
        
        logger.info(f"Successfully processed document {filename} with {len(chunks)} chunks")
        
    except Exception as e:
        logger.error(f"Error processing document {filename}: {e}")
        
        # Update document status to failed
        try:
            result = await db.execute(select(Document).where(Document.id == document_id))
            document = result.scalar_one_or_none()
            if document:
                document.status = "failed"
                document.processing_error = str(e)
                await db.commit()
        except Exception as db_error:
            logger.error(f"Error updating document status: {db_error}")
        
        # Clean up file
        await document_processor.cleanup_file(file_path)


@router.post("/upload", response_model=DocumentUploadResponse)
async def upload_document(
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    file: UploadFile = File(...),
    title: Optional[str] = Form(None),
    description: Optional[str] = Form(None),
    metadata: Optional[str] = Form("{}")
):
    """Upload and process a document."""
    
    try:
        # Validate file
        if not file.filename:
            raise ValidationError("No file provided")
        
        # Check document count limit
        result = await db.execute(select(Document))
        document_count = len(result.scalars().all())
        
        if document_count >= settings.max_documents:
            raise ValidationError(f"Maximum number of documents ({settings.max_documents}) reached")
        
        # Parse metadata
        import json
        try:
            metadata_dict = json.loads(metadata) if metadata else {}
        except json.JSONDecodeError:
            raise ValidationError("Invalid metadata JSON")
        
        # Generate unique filename
        file_ext = os.path.splitext(file.filename)[1]
        unique_filename = f"{uuid.uuid4()}{file_ext}"
        file_path = os.path.join(settings.upload_dir, unique_filename)
        
        # Save uploaded file
        os.makedirs(settings.upload_dir, exist_ok=True)
        with open(file_path, "wb") as buffer:
            content = await file.read()
            buffer.write(content)
        
        # Create document record
        document_id = str(uuid.uuid4())
        document = Document(
            id=uuid.UUID(document_id),
            title=title or file.filename,
            filename=file.filename,
            file_path=file_path,
            file_size=len(content),
            file_type=file_ext.lstrip('.').lower(),
            mime_type=file.content_type,
            description=description,
            metadata=metadata_dict,
            status="uploaded"
        )
        
        # Save to database
        db.add(document)
        await db.commit()
        
        # Start background processing
        background_tasks.add_task(
            process_document_background,
            file_path=file_path,
            filename=file.filename,
            title=title,
            description=description,
            metadata=metadata_dict,
            document_id=document_id,
            db=db
        )
        
        return DocumentUploadResponse(
            id=document_id,
            message="Document uploaded successfully and is being processed",
            status="processing"
        )
        
    except ValidationError:
        raise
    except Exception as e:
        logger.error(f"Error uploading document: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to upload document: {str(e)}")


@router.get("", response_model=DocumentListResponse)
async def list_documents(
    skip: int = 0,
    limit: int = 100,
    status: Optional[str] = None,
    db: AsyncSession = Depends(get_db)
):
    """List all documents with optional filtering."""
    
    try:
        query = select(Document).offset(skip).limit(limit)
        
        if status:
            query = query.where(Document.status == status)
        
        result = await db.execute(query)
        documents = result.scalars().all()
        
        # Get total count
        count_query = select(Document)
        if status:
            count_query = count_query.where(Document.status == status)
        
        count_result = await db.execute(count_query)
        total = len(count_result.scalars().all())
        
        return DocumentListResponse(
            documents=[DocumentResponse.from_orm(doc) for doc in documents],
            total=total,
            skip=skip,
            limit=limit
        )
        
    except Exception as e:
        logger.error(f"Error listing documents: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to list documents: {str(e)}")


@router.get("/{document_id}", response_model=DocumentResponse)
async def get_document(
    document_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Get document details by ID."""
    
    try:
        result = await db.execute(select(Document).where(Document.id == document_id))
        document = result.scalar_one_or_none()
        
        if not document:
            raise NotFoundError("Document not found", "document", document_id)
        
        return DocumentResponse.from_orm(document)
        
    except NotFoundError:
        raise
    except Exception as e:
        logger.error(f"Error getting document {document_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get document: {str(e)}")


@router.delete("/{document_id}")
async def delete_document(
    document_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Delete a document and its chunks."""
    
    try:
        # Get document
        result = await db.execute(select(Document).where(Document.id == document_id))
        document = result.scalar_one_or_none()
        
        if not document:
            raise NotFoundError("Document not found", "document", document_id)
        
        # Remove from vector store
        try:
            removed_count = await vector_store.remove_document_chunks(document_id)
            logger.info(f"Removed {removed_count} chunks from vector store")
        except Exception as e:
            logger.warning(f"Error removing chunks from vector store: {e}")
        
        # Delete chunks from database
        await db.execute(delete(DocumentChunk).where(DocumentChunk.document_id == document_id))
        
        # Delete document from database
        await db.execute(delete(Document).where(Document.id == document_id))
        
        # Clean up file
        if os.path.exists(document.file_path):
            try:
                os.remove(document.file_path)
                logger.info(f"Deleted file: {document.file_path}")
            except Exception as e:
                logger.warning(f"Error deleting file {document.file_path}: {e}")
        
        await db.commit()
        
        return {"message": "Document deleted successfully"}
        
    except NotFoundError:
        raise
    except Exception as e:
        logger.error(f"Error deleting document {document_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to delete document: {str(e)}")


@router.get("/{document_id}/chunks")
async def get_document_chunks(
    document_id: str,
    skip: int = 0,
    limit: int = 50,
    db: AsyncSession = Depends(get_db)
):
    """Get chunks for a specific document."""
    
    try:
        # Check if document exists
        result = await db.execute(select(Document).where(Document.id == document_id))
        document = result.scalar_one_or_none()
        
        if not document:
            raise NotFoundError("Document not found", "document", document_id)
        
        # Get chunks
        chunks_query = select(DocumentChunk).where(
            DocumentChunk.document_id == document_id
        ).offset(skip).limit(limit).order_by(DocumentChunk.chunk_index)
        
        chunks_result = await db.execute(chunks_query)
        chunks = chunks_result.scalars().all()
        
        # Get total count
        count_query = select(DocumentChunk).where(DocumentChunk.document_id == document_id)
        count_result = await db.execute(count_query)
        total = len(count_result.scalars().all())
        
        return {
            "document_id": document_id,
            "chunks": [chunk.to_dict() for chunk in chunks],
            "total": total,
            "skip": skip,
            "limit": limit
        }
        
    except NotFoundError:
        raise
    except Exception as e:
        logger.error(f"Error getting chunks for document {document_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get document chunks: {str(e)}")


@router.post("/{document_id}/reprocess")
async def reprocess_document(
    document_id: str,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
):
    """Reprocess a document."""
    
    try:
        # Get document
        result = await db.execute(select(Document).where(Document.id == document_id))
        document = result.scalar_one_or_none()
        
        if not document:
            raise NotFoundError("Document not found", "document", document_id)
        
        # Check if file still exists
        if not os.path.exists(document.file_path):
            raise ValidationError("Original file no longer exists")
        
        # Remove existing chunks from vector store
        try:
            await vector_store.remove_document_chunks(document_id)
        except Exception as e:
            logger.warning(f"Error removing existing chunks: {e}")
        
        # Delete existing chunks from database
        await db.execute(delete(DocumentChunk).where(DocumentChunk.document_id == document_id))
        
        # Update document status
        document.status = "processing"
        document.processing_error = None
        await db.commit()
        
        # Start background processing
        background_tasks.add_task(
            process_document_background,
            file_path=document.file_path,
            filename=document.filename,
            title=document.title,
            description=document.description,
            metadata=document.metadata,
            document_id=document_id,
            db=db
        )
        
        return {"message": "Document reprocessing started"}
        
    except (NotFoundError, ValidationError):
        raise
    except Exception as e:
        logger.error(f"Error reprocessing document {document_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to reprocess document: {str(e)}")