"""Vector store service for document embeddings."""

import os
import pickle
import numpy as np
from typing import List, Dict, Any, Tuple, Optional
from pathlib import Path
# import faiss  # Disabled for local development
from sklearn.metrics.pairwise import cosine_similarity
from sentence_transformers import SentenceTransformer
from loguru import logger

from app.config import get_settings
from app.core.exceptions import VectorStoreError
from app.models.document import DocumentChunk

settings = get_settings()


class VectorStore:
    """Simple vector store for document embeddings using scikit-learn."""
    
    def __init__(self):
        self.embedding_model = None
        self.vectors = []  # Store all vectors
        self.chunk_metadata = {}  # Maps vector IDs to chunk metadata
        self.vector_store_path = Path("./vector_store")
        self.vector_store_path.mkdir(exist_ok=True)
        
        # Initialize embedding model
        self._load_embedding_model()
        
        # Load existing vectors if available
        self._load_vectors()
    
    def _load_embedding_model(self):
        """Load the sentence transformer model."""
        try:
            logger.info(f"Loading embedding model: {settings.embedding_model}")
            self.embedding_model = SentenceTransformer(settings.embedding_model)
            logger.info("Embedding model loaded successfully")
        except Exception as e:
            raise VectorStoreError(f"Failed to load embedding model: {str(e)}")
    
    def _load_index(self):
        """Load existing FAISS index if available."""
        index_path = self.vector_store_path / "faiss_index.bin"
        metadata_path = self.vector_store_path / "metadata.pkl"
        
        if index_path.exists() and metadata_path.exists():
            try:
                # Load FAISS index
                self.index = faiss.read_index(str(index_path))
                
                # Load metadata
                with open(metadata_path, 'rb') as f:
                    self.chunk_metadata = pickle.load(f)
                
                logger.info(f"Loaded existing vector index with {self.index.ntotal} vectors")
            except Exception as e:
                logger.warning(f"Failed to load existing index: {e}")
                self._create_new_index()
        else:
            self._create_new_index()
    
    def _create_new_index(self):
        """Create a new FAISS index."""
        try:
            # Create FAISS index
            # Using IndexFlatIP for cosine similarity (after L2 normalization)
            self.index = faiss.IndexFlatIP(settings.vector_dimension)
            self.chunk_metadata = {}
            
            logger.info(f"Created new FAISS index with dimension {settings.vector_dimension}")
        except Exception as e:
            raise VectorStoreError(f"Failed to create FAISS index: {str(e)}")
    
    def _save_index(self):
        """Save FAISS index and metadata to disk."""
        try:
            index_path = self.vector_store_path / "faiss_index.bin"
            metadata_path = self.vector_store_path / "metadata.pkl"
            
            # Save FAISS index
            faiss.write_index(self.index, str(index_path))
            
            # Save metadata
            with open(metadata_path, 'wb') as f:
                pickle.dump(self.chunk_metadata, f)
            
            logger.info(f"Saved vector index with {self.index.ntotal} vectors")
        except Exception as e:
            logger.error(f"Failed to save index: {e}")
            raise VectorStoreError(f"Failed to save vector index: {str(e)}")
    
    async def add_chunks(self, chunks: List[DocumentChunk]) -> List[str]:
        """Add document chunks to the vector store."""
        if not chunks:
            return []
        
        try:
            # Extract text content
            texts = [chunk.content for chunk in chunks]
            
            # Generate embeddings
            logger.info(f"Generating embeddings for {len(texts)} chunks")
            embeddings = self.embedding_model.encode(
                texts,
                convert_to_numpy=True,
                show_progress_bar=True
            )
            
            # Normalize embeddings for cosine similarity
            faiss.normalize_L2(embeddings)
            
            # Add to FAISS index
            start_id = self.index.ntotal
            self.index.add(embeddings.astype(np.float32))
            
            # Store metadata
            vector_ids = []
            for i, chunk in enumerate(chunks):
                vector_id = str(start_id + i)
                vector_ids.append(vector_id)
                
                self.chunk_metadata[vector_id] = {
                    'chunk_id': str(chunk.id),
                    'document_id': str(chunk.document_id),
                    'content': chunk.content,
                    'chunk_index': chunk.chunk_index,
                    'word_count': chunk.word_count,
                    'character_count': chunk.character_count
                }
                
                # Update chunk with vector ID
                chunk.vector_id = vector_id
            
            # Save index
            self._save_index()
            
            logger.info(f"Added {len(chunks)} chunks to vector store")
            return vector_ids
            
        except Exception as e:
            logger.error(f"Error adding chunks to vector store: {e}")
            raise VectorStoreError(f"Failed to add chunks to vector store: {str(e)}")
    
    async def search(
        self,
        query: str,
        k: int = 5,
        score_threshold: float = 0.0
    ) -> List[Dict[str, Any]]:
        """Search for similar chunks."""
        if self.index.ntotal == 0:
            logger.warning("Vector store is empty")
            return []
        
        try:
            # Generate query embedding
            query_embedding = self.embedding_model.encode([query], convert_to_numpy=True)
            faiss.normalize_L2(query_embedding)
            
            # Search in FAISS index
            scores, indices = self.index.search(query_embedding.astype(np.float32), k)
            
            # Process results
            results = []
            for i, (score, idx) in enumerate(zip(scores[0], indices[0])):
                if idx == -1:  # No more results
                    break
                
                if score < score_threshold:
                    continue
                
                vector_id = str(idx)
                if vector_id in self.chunk_metadata:
                    metadata = self.chunk_metadata[vector_id]
                    result = {
                        'vector_id': vector_id,
                        'similarity_score': float(score),
                        'rank': i + 1,
                        **metadata
                    }
                    results.append(result)
            
            logger.info(f"Found {len(results)} similar chunks for query")
            return results
            
        except Exception as e:
            logger.error(f"Error searching vector store: {e}")
            raise VectorStoreError(f"Failed to search vector store: {str(e)}")
    
    async def remove_document_chunks(self, document_id: str) -> int:
        """Remove all chunks for a document from the vector store."""
        try:
            # Find vector IDs for the document
            vector_ids_to_remove = []
            for vector_id, metadata in self.chunk_metadata.items():
                if metadata['document_id'] == document_id:
                    vector_ids_to_remove.append(vector_id)
            
            if not vector_ids_to_remove:
                return 0
            
            # Remove from metadata
            for vector_id in vector_ids_to_remove:
                del self.chunk_metadata[vector_id]
            
            # For FAISS, we need to rebuild the index without the removed vectors
            # This is expensive but necessary for IndexFlatIP
            await self._rebuild_index()
            
            logger.info(f"Removed {len(vector_ids_to_remove)} chunks for document {document_id}")
            return len(vector_ids_to_remove)
            
        except Exception as e:
            logger.error(f"Error removing document chunks: {e}")
            raise VectorStoreError(f"Failed to remove document chunks: {str(e)}")
    
    async def _rebuild_index(self):
        """Rebuild the FAISS index (expensive operation)."""
        if not self.chunk_metadata:
            self._create_new_index()
            self._save_index()
            return
        
        try:
            # Get all remaining chunks
            remaining_texts = [metadata['content'] for metadata in self.chunk_metadata.values()]
            
            if not remaining_texts:
                self._create_new_index()
                self._save_index()
                return
            
            # Generate embeddings
            embeddings = self.embedding_model.encode(
                remaining_texts,
                convert_to_numpy=True,
                show_progress_bar=True
            )
            
            # Normalize embeddings
            faiss.normalize_L2(embeddings)
            
            # Create new index
            self._create_new_index()
            self.index.add(embeddings.astype(np.float32))
            
            # Update vector IDs in metadata
            new_metadata = {}
            for i, (old_vector_id, metadata) in enumerate(self.chunk_metadata.items()):
                new_vector_id = str(i)
                metadata_copy = metadata.copy()
                new_metadata[new_vector_id] = metadata_copy
            
            self.chunk_metadata = new_metadata
            
            # Save index
            self._save_index()
            
            logger.info("Successfully rebuilt vector index")
            
        except Exception as e:
            logger.error(f"Error rebuilding index: {e}")
            raise VectorStoreError(f"Failed to rebuild vector index: {str(e)}")
    
    def get_stats(self) -> Dict[str, Any]:
        """Get vector store statistics."""
        return {
            'total_vectors': self.index.ntotal if self.index else 0,
            'vector_dimension': settings.vector_dimension,
            'embedding_model': settings.embedding_model,
            'index_type': type(self.index).__name__ if self.index else None,
            'metadata_count': len(self.chunk_metadata)
        }
    
    async def health_check(self) -> bool:
        """Check if vector store is healthy."""
        try:
            if self.embedding_model is None:
                return False
            
            if self.index is None:
                return False
            
            # Test embedding generation
            test_embedding = self.embedding_model.encode(["test"], convert_to_numpy=True)
            
            return test_embedding.shape[1] == settings.vector_dimension
            
        except Exception as e:
            logger.error(f"Vector store health check failed: {e}")
            return False


# Global instance
vector_store = VectorStore()