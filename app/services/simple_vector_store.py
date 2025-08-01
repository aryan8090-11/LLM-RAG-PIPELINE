"""Simple vector store service for document embeddings."""

import os
import pickle
import numpy as np
from typing import List, Dict, Any, Tuple, Optional
from pathlib import Path
from sklearn.metrics.pairwise import cosine_similarity
from sentence_transformers import SentenceTransformer
from loguru import logger

from app.config import get_settings
from app.core.exceptions import VectorStoreError

settings = get_settings()


class SimpleVectorStore:
    """Simple vector store for document embeddings using scikit-learn."""
    
    def __init__(self):
        self.embedding_model = None
        self.vectors = []  # Store all vectors as numpy array
        self.chunk_metadata = []  # Store metadata for each vector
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
            logger.error(f"Failed to load embedding model: {e}")
            raise VectorStoreError(f"Failed to load embedding model: {e}")
    
    def _load_vectors(self):
        """Load existing vectors from disk."""
        vectors_file = self.vector_store_path / "vectors.pkl"
        metadata_file = self.vector_store_path / "metadata.pkl"
        
        try:
            if vectors_file.exists() and metadata_file.exists():
                with open(vectors_file, 'rb') as f:
                    self.vectors = pickle.load(f)
                with open(metadata_file, 'rb') as f:
                    self.chunk_metadata = pickle.load(f)
                logger.info(f"Loaded {len(self.vectors)} vectors from disk")
            else:
                logger.info("No existing vectors found, starting fresh")
        except Exception as e:
            logger.warning(f"Failed to load existing vectors: {e}")
            self.vectors = []
            self.chunk_metadata = []
    
    def _save_vectors(self):
        """Save vectors to disk."""
        vectors_file = self.vector_store_path / "vectors.pkl"
        metadata_file = self.vector_store_path / "metadata.pkl"
        
        try:
            with open(vectors_file, 'wb') as f:
                pickle.dump(self.vectors, f)
            with open(metadata_file, 'wb') as f:
                pickle.dump(self.chunk_metadata, f)
            logger.info(f"Saved {len(self.vectors)} vectors to disk")
        except Exception as e:
            logger.error(f"Failed to save vectors: {e}")
    
    def add_chunks(self, chunks: List[Dict[str, Any]]) -> List[str]:
        """Add document chunks to the vector store."""
        try:
            if not chunks:
                return []
            
            # Extract text content
            texts = [chunk['content'] for chunk in chunks]
            
            # Generate embeddings
            logger.info(f"Generating embeddings for {len(texts)} chunks")
            embeddings = self.embedding_model.encode(texts, show_progress_bar=True)
            
            # Add to storage
            vector_ids = []
            for i, (embedding, chunk) in enumerate(zip(embeddings, chunks)):
                vector_id = f"vec_{len(self.vectors)}"
                
                self.vectors.append(embedding)
                self.chunk_metadata.append({
                    'vector_id': vector_id,
                    'chunk_id': chunk.get('chunk_id', f"chunk_{i}"),
                    'document_id': chunk.get('document_id'),
                    'content': chunk['content'],
                    'document_title': chunk.get('document_title', ''),
                    'start_page': chunk.get('start_page'),
                    'end_page': chunk.get('end_page'),
                })
                vector_ids.append(vector_id)
            
            # Save to disk
            self._save_vectors()
            
            logger.info(f"Added {len(chunks)} chunks to vector store")
            return vector_ids
            
        except Exception as e:
            logger.error(f"Failed to add chunks to vector store: {e}")
            raise VectorStoreError(f"Failed to add chunks: {e}")
    
    def search(self, query: str, max_results: int = 5) -> List[Dict[str, Any]]:
        """Search for similar chunks."""
        try:
            if not self.vectors:
                logger.warning("No vectors in store")
                return []
            
            # Generate query embedding
            query_embedding = self.embedding_model.encode([query])
            
            # Convert vectors to numpy array if needed
            if isinstance(self.vectors, list):
                vectors_array = np.array(self.vectors)
            else:
                vectors_array = self.vectors
            
            # Calculate similarities
            similarities = cosine_similarity(query_embedding, vectors_array)[0]
            
            # Get top results
            top_indices = np.argsort(similarities)[::-1][:max_results]
            
            results = []
            for i, idx in enumerate(top_indices):
                if similarities[idx] > 0.1:  # Minimum similarity threshold
                    metadata = self.chunk_metadata[idx].copy()
                    metadata['similarity_score'] = float(similarities[idx])
                    metadata['rank'] = i + 1
                    results.append(metadata)
            
            logger.info(f"Found {len(results)} similar chunks for query")
            return results
            
        except Exception as e:
            logger.error(f"Failed to search vector store: {e}")
            raise VectorStoreError(f"Search failed: {e}")
    
    def delete_document_chunks(self, document_id: str):
        """Delete all chunks for a document."""
        try:
            # Find indices to remove
            indices_to_remove = []
            for i, metadata in enumerate(self.chunk_metadata):
                if metadata.get('document_id') == document_id:
                    indices_to_remove.append(i)
            
            # Remove in reverse order to maintain indices
            for idx in reversed(indices_to_remove):
                del self.vectors[idx]
                del self.chunk_metadata[idx]
            
            # Save changes
            self._save_vectors()
            
            logger.info(f"Removed {len(indices_to_remove)} chunks for document {document_id}")
            
        except Exception as e:
            logger.error(f"Failed to delete document chunks: {e}")
            raise VectorStoreError(f"Failed to delete chunks: {e}")
    
    def get_stats(self) -> Dict[str, Any]:
        """Get vector store statistics."""
        return {
            'total_vectors': len(self.vectors),
            'vector_dimension': len(self.vectors[0]) if self.vectors else 0,
            'embedding_model': settings.embedding_model
        }
    
    def health_check(self) -> bool:
        """Check if vector store is healthy."""
        try:
            if self.embedding_model is None:
                return False
            
            # Test embedding generation
            test_embedding = self.embedding_model.encode(["test"])
            return len(test_embedding) > 0
            
        except Exception:
            return False
    
    def rebuild_index(self):
        """Rebuild the vector index (no-op for simple store)."""
        logger.info("Rebuild index called (no-op for simple vector store)")
        pass


# Create global instance
vector_store = SimpleVectorStore()