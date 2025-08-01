"""Document processing service."""

import os
import hashlib
import mimetypes
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime

import PyPDF2
from docx import Document as DocxDocument
from loguru import logger

from app.config import get_settings
from app.core.exceptions import DocumentProcessingError, ValidationError
from app.models.document import Document, DocumentChunk

settings = get_settings()


class DocumentProcessor:
    """Service for processing uploaded documents."""
    
    def __init__(self):
        self.supported_types = {
            '.pdf': self._process_pdf,
            '.docx': self._process_docx,
            '.txt': self._process_text,
            '.md': self._process_text
        }
    
    async def process_document(
        self,
        file_path: str,
        filename: str,
        title: Optional[str] = None,
        description: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Tuple[Document, List[DocumentChunk]]:
        """Process a document and create chunks."""
        
        try:
            # Validate file
            self._validate_file(file_path, filename)
            
            # Get file info
            file_info = self._get_file_info(file_path, filename)
            
            # Extract text content
            content, page_count = await self._extract_content(file_path, file_info['file_type'])
            
            # Create document record
            document = Document(
                title=title or filename,
                filename=filename,
                file_path=file_path,
                file_size=file_info['file_size'],
                file_type=file_info['file_type'],
                mime_type=file_info['mime_type'],
                page_count=page_count,
                word_count=len(content.split()),
                character_count=len(content),
                description=description,
                metadata=metadata or {},
                status="processing"
            )
            
            # Create chunks
            chunks = await self._create_chunks(content, document)
            
            # Update document status
            document.status = "processed"
            document.processed_at = datetime.utcnow()
            
            logger.info(f"Successfully processed document: {filename} ({len(chunks)} chunks)")
            
            return document, chunks
            
        except Exception as e:
            logger.error(f"Error processing document {filename}: {e}")
            raise DocumentProcessingError(f"Failed to process document: {str(e)}")
    
    def _validate_file(self, file_path: str, filename: str) -> None:
        """Validate uploaded file."""
        
        # Check if file exists
        if not os.path.exists(file_path):
            raise ValidationError("File not found")
        
        # Check file size
        file_size = os.path.getsize(file_path)
        if file_size > settings.max_file_size:
            raise ValidationError(f"File size exceeds maximum allowed size of {settings.max_file_size} bytes")
        
        # Check file extension
        file_ext = Path(filename).suffix.lower()
        if file_ext.lstrip('.') not in settings.allowed_extensions:
            raise ValidationError(f"File type not supported. Allowed types: {', '.join(settings.allowed_extensions)}")
        
        # Check if file type is supported
        if file_ext not in self.supported_types:
            raise ValidationError(f"File type {file_ext} is not supported for processing")
    
    def _get_file_info(self, file_path: str, filename: str) -> Dict[str, Any]:
        """Get file information."""
        
        file_size = os.path.getsize(file_path)
        file_ext = Path(filename).suffix.lower()
        mime_type, _ = mimetypes.guess_type(filename)
        
        return {
            'file_size': file_size,
            'file_type': file_ext.lstrip('.'),
            'mime_type': mime_type
        }
    
    async def _extract_content(self, file_path: str, file_type: str) -> Tuple[str, int]:
        """Extract text content from file."""
        
        file_ext = f".{file_type}"
        
        if file_ext not in self.supported_types:
            raise DocumentProcessingError(f"Unsupported file type: {file_type}")
        
        processor = self.supported_types[file_ext]
        return await processor(file_path)
    
    async def _process_pdf(self, file_path: str) -> Tuple[str, int]:
        """Process PDF file."""
        
        try:
            content = ""
            page_count = 0
            
            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                page_count = len(pdf_reader.pages)
                
                # Check page limit
                if page_count > settings.max_pages_per_document:
                    raise DocumentProcessingError(
                        f"Document has {page_count} pages, exceeding the maximum of {settings.max_pages_per_document}"
                    )
                
                for page_num, page in enumerate(pdf_reader.pages):
                    try:
                        page_text = page.extract_text()
                        if page_text:
                            content += f"\n--- Page {page_num + 1} ---\n{page_text}\n"
                    except Exception as e:
                        logger.warning(f"Error extracting text from page {page_num + 1}: {e}")
                        continue
            
            if not content.strip():
                raise DocumentProcessingError("No text content could be extracted from the PDF")
            
            return content.strip(), page_count
            
        except PyPDF2.errors.PdfReadError as e:
            raise DocumentProcessingError(f"Invalid PDF file: {str(e)}")
        except Exception as e:
            raise DocumentProcessingError(f"Error processing PDF: {str(e)}")
    
    async def _process_docx(self, file_path: str) -> Tuple[str, int]:
        """Process DOCX file."""
        
        try:
            doc = DocxDocument(file_path)
            content = ""
            
            # Extract text from paragraphs
            for paragraph in doc.paragraphs:
                if paragraph.text.strip():
                    content += paragraph.text + "\n"
            
            # Extract text from tables
            for table in doc.tables:
                for row in table.rows:
                    row_text = []
                    for cell in row.cells:
                        if cell.text.strip():
                            row_text.append(cell.text.strip())
                    if row_text:
                        content += " | ".join(row_text) + "\n"
            
            if not content.strip():
                raise DocumentProcessingError("No text content could be extracted from the DOCX file")
            
            # Estimate page count (rough approximation)
            word_count = len(content.split())
            page_count = max(1, word_count // 250)  # Assuming ~250 words per page
            
            return content.strip(), page_count
            
        except Exception as e:
            raise DocumentProcessingError(f"Error processing DOCX file: {str(e)}")
    
    async def _process_text(self, file_path: str) -> Tuple[str, int]:
        """Process text file (TXT, MD)."""
        
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                content = file.read()
            
            if not content.strip():
                raise DocumentProcessingError("Text file is empty")
            
            # Estimate page count
            word_count = len(content.split())
            page_count = max(1, word_count // 250)  # Assuming ~250 words per page
            
            return content.strip(), page_count
            
        except UnicodeDecodeError:
            # Try with different encoding
            try:
                with open(file_path, 'r', encoding='latin-1') as file:
                    content = file.read()
                
                word_count = len(content.split())
                page_count = max(1, word_count // 250)
                
                return content.strip(), page_count
                
            except Exception as e:
                raise DocumentProcessingError(f"Error reading text file: {str(e)}")
        
        except Exception as e:
            raise DocumentProcessingError(f"Error processing text file: {str(e)}")
    
    async def _create_chunks(self, content: str, document: Document) -> List[DocumentChunk]:
        """Create document chunks for vector storage."""
        
        chunks = []
        chunk_size = settings.chunk_size
        chunk_overlap = settings.chunk_overlap
        
        # Split content into sentences for better chunking
        sentences = self._split_into_sentences(content)
        
        current_chunk = ""
        current_word_count = 0
        chunk_index = 0
        
        for sentence in sentences:
            sentence_words = len(sentence.split())
            
            # Check if adding this sentence would exceed chunk size
            if current_word_count + sentence_words > chunk_size and current_chunk:
                # Create chunk
                chunk = DocumentChunk(
                    document_id=document.id,
                    content=current_chunk.strip(),
                    chunk_index=chunk_index,
                    word_count=current_word_count,
                    character_count=len(current_chunk),
                    embedding_model=settings.embedding_model
                )
                chunks.append(chunk)
                
                # Start new chunk with overlap
                if chunk_overlap > 0:
                    overlap_words = current_chunk.split()[-chunk_overlap:]
                    current_chunk = " ".join(overlap_words) + " " + sentence
                    current_word_count = len(overlap_words) + sentence_words
                else:
                    current_chunk = sentence
                    current_word_count = sentence_words
                
                chunk_index += 1
            else:
                # Add sentence to current chunk
                if current_chunk:
                    current_chunk += " " + sentence
                else:
                    current_chunk = sentence
                current_word_count += sentence_words
        
        # Add final chunk if there's remaining content
        if current_chunk.strip():
            chunk = DocumentChunk(
                document_id=document.id,
                content=current_chunk.strip(),
                chunk_index=chunk_index,
                word_count=current_word_count,
                character_count=len(current_chunk),
                embedding_model=settings.embedding_model
            )
            chunks.append(chunk)
        
        logger.info(f"Created {len(chunks)} chunks for document {document.filename}")
        
        return chunks
    
    def _split_into_sentences(self, text: str) -> List[str]:
        """Split text into sentences."""
        
        # Simple sentence splitting (can be improved with NLTK or spaCy)
        import re
        
        # Split on sentence endings
        sentences = re.split(r'[.!?]+', text)
        
        # Clean and filter sentences
        cleaned_sentences = []
        for sentence in sentences:
            sentence = sentence.strip()
            if sentence and len(sentence) > 10:  # Filter out very short sentences
                cleaned_sentences.append(sentence)
        
        return cleaned_sentences
    
    def calculate_file_hash(self, file_path: str) -> str:
        """Calculate MD5 hash of file for deduplication."""
        
        hash_md5 = hashlib.md5()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_md5.update(chunk)
        return hash_md5.hexdigest()
    
    async def cleanup_file(self, file_path: str) -> None:
        """Clean up uploaded file."""
        
        try:
            if os.path.exists(file_path):
                os.remove(file_path)
                logger.info(f"Cleaned up file: {file_path}")
        except Exception as e:
            logger.warning(f"Failed to cleanup file {file_path}: {e}")


# Global instance
document_processor = DocumentProcessor()