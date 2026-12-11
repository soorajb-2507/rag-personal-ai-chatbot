import numpy as np
from sklearn.metrics.pairwise import cosine_similarity


def compute_cosine_similarity(query_vec: np.ndarray, doc_vecs: np.ndarray) -> np.ndarray:
    """
    Calculate exact cosine similarity scores between a query embedding and document embeddings.
    Assumes vectors may or may not already be L2-normalized.
    Returns: 1D array of similarity scores in [-1.0, 1.0].
    """
    if doc_vecs.ndim == 1:
        doc_vecs = doc_vecs.reshape(1, -1)
    if query_vec.ndim == 1:
        query_vec = query_vec.reshape(1, -1)

    if doc_vecs.shape[0] == 0:
        return np.array([], dtype=np.float32)

    # Use scikit-learn cosine_similarity
    scores = cosine_similarity(query_vec, doc_vecs)[0]
    return np.clip(scores, -1.0, 1.0).astype(np.float32)


# -------------------------------------------------------------
# RAG Information Retrieval Evaluation Metrics
# -------------------------------------------------------------
def calculate_precision_at_k(retrieved_docs: list[str], ground_truth_docs: list[str], k: int = 5) -> float:
    """
    Precision@K = (# of retrieved relevant docs in top-K) / K
    """
    if not ground_truth_docs or k <= 0:
        return 0.0
    top_k_retrieved = [doc.lower().strip() for doc in retrieved_docs[:k]]
    target_docs = set(doc.lower().strip() for doc in ground_truth_docs)

    relevant_retrieved = sum(1 for doc in top_k_retrieved if any(tgt in doc for tgt in target_docs))
    return round(relevant_retrieved / min(k, len(top_k_retrieved) if top_k_retrieved else 1), 4)


def calculate_recall_at_k(retrieved_docs: list[str], ground_truth_docs: list[str], k: int = 5) -> float:
    """
    Recall@K = (# of retrieved relevant docs in top-K) / (# of total relevant docs)
    """
    if not ground_truth_docs or not retrieved_docs:
        return 0.0
    top_k_retrieved = [doc.lower().strip() for doc in retrieved_docs[:k]]
    target_docs = set(doc.lower().strip() for doc in ground_truth_docs)

    matched_targets = set()
    for doc in top_k_retrieved:
        for tgt in target_docs:
            if tgt in doc:
                matched_targets.add(tgt)

    return round(len(matched_targets) / len(target_docs), 4)


def calculate_reciprocal_rank(retrieved_docs: list[str], ground_truth_docs: list[str]) -> float:
    """
    Reciprocal Rank = 1 / (rank of first relevant document)
    Returns 0.0 if no relevant document is retrieved.
    """
    if not ground_truth_docs or not retrieved_docs:
        return 0.0
    target_docs = set(doc.lower().strip() for doc in ground_truth_docs)

    for rank, doc in enumerate(retrieved_docs, start=1):
        doc_clean = doc.lower().strip()
        if any(tgt in doc_clean for tgt in target_docs):
            return round(1.0 / rank, 4)
    return 0.0


def calculate_mrr(reciprocal_ranks: list[float]) -> float:
    """Mean Reciprocal Rank across multiple queries."""
    if not reciprocal_ranks:
        return 0.0
    return round(float(np.mean(reciprocal_ranks)), 4)
