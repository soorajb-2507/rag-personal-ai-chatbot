import json
import logging
import threading
from pathlib import Path
from typing import Optional
import numpy as np
import faiss

from ..config import settings
from ..database import get_all_chunks

logger = logging.getLogger(__name__)


class FAISSVectorStore:
    """
    Thread-safe FAISS Vector Database wrapper.
    Uses Inner Product (IndexFlatIP) on L2-normalized embeddings for exact Cosine Similarity.
    """
    _instance: Optional["FAISSVectorStore"] = None
    _lock = threading.Lock()

    def __init__(self):
        self.dimension = settings.EMBEDDING_DIMENSION
        self.index_path = settings.FAISS_INDEX_PATH
        self.metadata_path = settings.FAISS_METADATA_PATH
        self.index: Optional[faiss.Index] = None
        self.chunks_metadata: list[dict] = []
        self._op_lock = threading.Lock()
        self._load_or_init()

    @classmethod
    def get_instance(cls) -> "FAISSVectorStore":
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = cls()
        return cls._instance

    def _load_or_init(self):
        """Load FAISS index and metadata from disk if available, else initialize new."""
        with self._op_lock:
            if self.index_path.exists() and self.metadata_path.exists():
                try:
                    logger.info(f"Loading FAISS index from {self.index_path}")
                    self.index = faiss.read_index(str(self.index_path))
                    with open(self.metadata_path, "r", encoding="utf-8") as f:
                        self.chunks_metadata = json.load(f)
                    logger.info(f"Loaded FAISS index with {self.index.ntotal} vectors and {len(self.chunks_metadata)} metadata entries.")
                    return
                except Exception as e:
                    logger.warning(f"Failed to load existing FAISS index: {e}. Reinitializing new index.", exc_info=True)

            # Initialize new IndexFlatIP
            self.index = faiss.IndexFlatIP(self.dimension)
            self.chunks_metadata = []
            logger.info(f"Initialized new FAISS IndexFlatIP with dimension {self.dimension}")

    def save(self):
        """Save FAISS index and metadata to local disk."""
        try:
            if self.index is not None:
                faiss.write_index(self.index, str(self.index_path))
            with open(self.metadata_path, "w", encoding="utf-8") as f:
                json.dump(self.chunks_metadata, f, ensure_ascii=False, indent=2)
            logger.info("Saved FAISS index and metadata to disk.")
        except Exception as e:
            logger.error(f"Failed to save FAISS index: {e}", exc_info=True)

    def add_chunks(self, chunks: list[dict], embeddings: np.ndarray):
        """
        Add document chunks and their L2-normalized embeddings to FAISS index.
        """
        if not chunks or embeddings.shape[0] == 0:
            return

        with self._op_lock:
            if self.index is None:
                self.index = faiss.IndexFlatIP(self.dimension)

            embeddings_f32 = embeddings.astype(np.float32)
            self.index.add(embeddings_f32)
            self.chunks_metadata.extend(chunks)
            self.save()
            logger.info(f"Added {len(chunks)} chunks to FAISS. Total vectors: {self.index.ntotal}")

    def search(self, query_embedding: np.ndarray, top_k: int = 5, threshold: float = 0.0) -> list[tuple[dict, float]]:
        """
        Search for top_k most similar chunks to query_embedding with similarity >= threshold.
        Returns: list of (chunk_dict, cosine_similarity_score) sorted by score descending.
        """
        if self.index is None or self.index.ntotal == 0 or not self.chunks_metadata:
            return []

        if query_embedding.ndim == 1:
            query_embedding = query_embedding.reshape(1, -1).astype(np.float32)

        with self._op_lock:
            actual_k = min(top_k, self.index.ntotal)
            if actual_k <= 0:
                return []

            distances, indices = self.index.search(query_embedding, actual_k)
            scores = distances[0]
            idx_list = indices[0]

            results = []
            for idx, score in zip(idx_list, scores):
                if idx < 0 or idx >= len(self.chunks_metadata):
                    continue
                score_float = float(score)
                if score_float >= threshold:
                    chunk = self.chunks_metadata[idx]
                    results.append((chunk, round(score_float, 4)))

            return results

    def delete_document(self, document_id: str):
        """
        Remove all chunks for a specific document ID and rebuild the index.
        """
        with self._op_lock:
            # Filter remaining chunks
            remaining_indices = [
                i for i, chunk in enumerate(self.chunks_metadata)
                if chunk.get("document_id") != document_id
            ]

            if len(remaining_indices) == len(self.chunks_metadata):
                logger.info(f"No chunks found for doc_id {document_id} in FAISS index.")
                return

            if not remaining_indices:
                # All chunks deleted
                self.index = faiss.IndexFlatIP(self.dimension)
                self.chunks_metadata = []
                self.save()
                logger.info(f"Deleted all chunks for doc_id {document_id}. Index is now empty.")
                return

            # Reconstruct vectors for remaining items
            retained_vectors = np.array([
                self.index.reconstruct(i) for i in remaining_indices
            ], dtype=np.float32)
            retained_metadata = [self.chunks_metadata[i] for i in remaining_indices]

            new_index = faiss.IndexFlatIP(self.dimension)
            new_index.add(retained_vectors)
            self.index = new_index
            self.chunks_metadata = retained_metadata
            self.save()
            logger.info(f"Deleted chunks for doc_id {document_id}. Remaining vectors: {self.index.ntotal}")

    def rebuild_index(self, chunks: list[dict], embeddings: np.ndarray):
        """Full rebuild of index from given chunks and embeddings."""
        with self._op_lock:
            self.index = faiss.IndexFlatIP(self.dimension)
            self.chunks_metadata = []
            if chunks and embeddings.shape[0] > 0:
                self.index.add(embeddings.astype(np.float32))
                self.chunks_metadata = list(chunks)
            self.save()
            logger.info(f"Rebuilt FAISS index with {len(self.chunks_metadata)} chunks.")

    @property
    def total_chunks(self) -> int:
        return self.index.ntotal if self.index is not None else 0


def get_vector_store() -> FAISSVectorStore:
    return FAISSVectorStore.get_instance()
