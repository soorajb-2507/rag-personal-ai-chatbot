import logging
from typing import Optional
import numpy as np
from ..config import settings
from ..ml.embeddings import get_embedding_manager
from .vector_store import get_vector_store

logger = logging.getLogger(__name__)


class Retriever:
    """
    RAG Semantic Retriever:
    Encodes queries into dense vector space, queries FAISS index,
    and applies similarity threshold filtering.
    """

    def __init__(self):
        self.embedding_mgr = get_embedding_manager()
        self.vector_store = get_vector_store()

    def retrieve(
        self,
        query: str,
        top_k: Optional[int] = None,
        threshold: Optional[float] = None
    ) -> tuple[list[tuple[dict, float]], np.ndarray]:
        """
        Execute semantic retrieval for a user question.
        Returns:
            (retrieved_chunks_with_scores, query_embedding)
        """
        k = top_k if top_k is not None else settings.TOP_K
        sim_threshold = threshold if threshold is not None else settings.SIMILARITY_THRESHOLD

        # 1. Embed query
        query_embedding = self.embedding_mgr.embed_query(query)

        # 2. Vector search in FAISS
        results = self.vector_store.search(
            query_embedding=query_embedding,
            top_k=k,
            threshold=sim_threshold
        )

        logger.info(f"Retrieved {len(results)} chunks for query: '{query[:50]}...' (Top-K={k}, Threshold={sim_threshold})")
        return results, query_embedding


_retriever_instance: Optional[Retriever] = None


def get_retriever() -> Retriever:
    global _retriever_instance
    if _retriever_instance is None:
        _retriever_instance = Retriever()
    return _retriever_instance
