import logging
import threading
from typing import Optional
import numpy as np
from ..config import settings

logger = logging.getLogger(__name__)


class EmbeddingManager:
    """Thread-safe Singleton Embedding Manager using Sentence-Transformers."""
    _instance: Optional["EmbeddingManager"] = None
    _lock = threading.Lock()

    def __init__(self):
        self.model_name = settings.EMBEDDING_MODEL
        self._model = None
        self._device = "cpu"
        self._is_loaded = False
        self._load_lock = threading.Lock()

    @classmethod
    def get_instance(cls) -> "EmbeddingManager":
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = cls()
        return cls._instance

    def load_model(self):
        """Lazy load the sentence transformer model on demand."""
        if self._is_loaded and self._model is not None:
            return self._model

        with self._load_lock:
            if self._is_loaded and self._model is not None:
                return self._model

            try:
                import torch
                from sentence_transformers import SentenceTransformer

                # Auto-detect CUDA GPU if available, otherwise use CPU
                self._device = "cuda" if torch.cuda.is_available() else "cpu"
                logger.info(f"Loading embedding model '{self.model_name}' on device '{self._device}'...")

                # Prefer cached local model files first to avoid network calls / delays when offline
                try:
                    self._model = SentenceTransformer(
                        self.model_name,
                        device=self._device,
                        local_files_only=True,
                    )
                except Exception:
                    logger.info(f"Local cache miss for '{self.model_name}'; downloading from Hugging Face Hub...")
                    self._model = SentenceTransformer(
                        self.model_name,
                        device=self._device,
                        local_files_only=False,
                    )
                self._is_loaded = True
                logger.info(f"Successfully loaded embedding model '{self.model_name}' ({self._device})")
                return self._model
            except Exception as e:
                logger.error(f"Error loading embedding model '{self.model_name}': {e}", exc_info=True)
                raise RuntimeError(f"Failed to load embedding model: {e}")

    @property
    def device(self) -> str:
        return self._device

    @property
    def is_loaded(self) -> bool:
        return self._is_loaded

    def embed_documents(self, texts: list[str], batch_size: int = 32) -> np.ndarray:
        """
        Generate L2-normalized embeddings for a list of document chunks.
        Returns: 2D numpy array of shape (N, embedding_dim) as float32.
        """
        if not texts:
            return np.empty((0, settings.EMBEDDING_DIMENSION), dtype=np.float32)

        model = self.load_model()
        try:
            # sentence-transformers normalize_embeddings=True calculates L2 unit vectors
            embeddings = model.encode(
                texts,
                batch_size=batch_size,
                show_progress_bar=False,
                convert_to_numpy=True,
                normalize_embeddings=True
            )
            return embeddings.astype(np.float32)
        except Exception as e:
            logger.error(f"Failed to generate document embeddings: {e}", exc_info=True)
            raise

    def embed_query(self, query: str) -> np.ndarray:
        """
        Generate L2-normalized embedding for a single user query.
        Returns: 1D numpy array of shape (embedding_dim,) as float32.
        """
        if not query or not query.strip():
            return np.zeros((settings.EMBEDDING_DIMENSION,), dtype=np.float32)

        model = self.load_model()
        try:
            embedding = model.encode(
                query.strip(),
                show_progress_bar=False,
                convert_to_numpy=True,
                normalize_embeddings=True
            )
            return embedding.astype(np.float32)
        except Exception as e:
            logger.error(f"Failed to generate query embedding: {e}", exc_info=True)
            raise


# Global helper accessor
def get_embedding_manager() -> EmbeddingManager:
    return EmbeddingManager.get_instance()
