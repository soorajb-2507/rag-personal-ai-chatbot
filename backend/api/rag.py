import time
import logging
from fastapi import APIRouter, HTTPException
from fastapi.concurrency import run_in_threadpool

from ..config import settings
from ..rag.query_processor import get_query_processor
from ..rag.pipeline import get_rag_pipeline
from ..ml.similarity import (
    calculate_precision_at_k,
    calculate_recall_at_k,
    calculate_reciprocal_rank,
    calculate_mrr
)
from ..models.schemas import (
    DebugRAGRequest,
    DebugRAGResponse,
    DebugChunkDetail,
    EvaluateRequest,
    EvaluateResponse,
    TestCaseEvaluationResult
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/rag", tags=["RAG & ML Evaluation"])


@router.post("/debug", response_model=DebugRAGResponse)
async def debug_rag_pipeline(request: DebugRAGRequest):
    """
    Developer Debug Endpoint:
    Traces Query -> Query Embedding -> FAISS Semantic Search -> Similarity Scores -> Context Construction -> LLM Prompt -> LLM Generation.
    """
    processor = get_query_processor()
    pipeline = get_rag_pipeline()

    start_time = time.time()
    processed = await run_in_threadpool(
        processor.process_query,
        query=request.query,
        top_k=request.top_k,
        threshold=request.similarity_threshold,
        use_rag=True
    )

    query_embedding = processed["query_embedding"]
    embedding_sample = query_embedding[:10].tolist() if query_embedding.size > 0 else []
    retrieved_items = processed["retrieved_items"]

    debug_chunks = [
        DebugChunkDetail(
            chunk_id=c.get("id", str(i)),
            document_name=c.get("document_name", "Unknown"),
            page_number=c.get("page_number"),
            section=c.get("section"),
            similarity_score=score,
            raw_text=c.get("chunk_text", "")
        )
        for i, (c, score) in enumerate(retrieved_items, start=1)
    ]

    # Generate LLM response reusing already-computed retrieval
    llm_result = await pipeline.generate_response_sync(
        query=request.query,
        top_k=request.top_k,
        threshold=request.similarity_threshold,
        use_rag=True,
        precomputed_processed=processed
    )

    elapsed_ms = round((time.time() - start_time) * 1000, 2)

    return DebugRAGResponse(
        query=processed["query"],
        query_embedding_sample=embedding_sample,
        embedding_dimension=len(query_embedding) if query_embedding.size > 0 else settings.EMBEDDING_DIMENSION,
        retrieved_chunks=debug_chunks,
        retrieved_count=len(debug_chunks),
        constructed_context=processed["context_str"],
        constructed_system_prompt=processed["system_prompt"],
        llm_prompt=processed["messages_payload"][-1]["content"] if processed["messages_payload"] else "",
        llm_response=llm_result.get("content"),
        generation_time_ms=elapsed_ms
    )


@router.post("/evaluate", response_model=EvaluateResponse)
async def evaluate_rag_retrieval(request: EvaluateRequest):
    """
    RAG Evaluation Endpoint:
    Calculates Information Retrieval metrics (Precision@K, Recall@K, MRR) across test questions.
    """
    if not request.test_cases:
        raise HTTPException(status_code=400, detail="At least one test case must be provided.")

    processor = get_query_processor()
    pipeline = get_rag_pipeline()
    k = request.top_k or settings.TOP_K

    results = []
    precision_list = []
    recall_list = []
    rr_list = []

    for item in request.test_cases:
        processed = await run_in_threadpool(
            processor.process_query,
            query=item.question,
            top_k=k,
            threshold=0.0,  # Evaluate raw top-K ranking
            use_rag=True
        )

        retrieved_items = processed["retrieved_items"]
        retrieved_docs = [c.get("document_name", "") for c, _ in retrieved_items]
        similarity_scores = [score for _, score in retrieved_items]

        # Calculate metrics if ground truth documents are provided
        if item.expected_doc_names:
            p_k = calculate_precision_at_k(retrieved_docs, item.expected_doc_names, k=k)
            r_k = calculate_recall_at_k(retrieved_docs, item.expected_doc_names, k=k)
            rr = calculate_reciprocal_rank(retrieved_docs, item.expected_doc_names)
        else:
            # Fallback based on keyword matching in chunks
            matched_count = 0
            for c, _ in retrieved_items:
                c_text = c.get("chunk_text", "").lower()
                if any(kw.lower() in c_text for kw in item.expected_keywords):
                    matched_count += 1
            p_k = round(matched_count / max(1, len(retrieved_items)), 4) if retrieved_items else 0.0
            r_k = 1.0 if matched_count > 0 else 0.0
            rr = 1.0 if matched_count > 0 else 0.0

        precision_list.append(p_k)
        recall_list.append(r_k)
        rr_list.append(rr)

        # Generate sample answer reusing precomputed retrieval
        sample_resp = await pipeline.generate_response_sync(
            query=item.question,
            top_k=k,
            use_rag=True,
            precomputed_processed=processed
        )

        results.append(TestCaseEvaluationResult(
            question=item.question,
            retrieved_docs=retrieved_docs,
            retrieved_chunks_count=len(retrieved_items),
            precision_at_k=p_k,
            recall_at_k=r_k,
            reciprocal_rank=rr,
            similarity_scores=similarity_scores,
            sample_answer=sample_resp.get("content")
        ))

    mean_p = round(float(sum(precision_list) / len(precision_list)), 4) if precision_list else 0.0
    mean_r = round(float(sum(recall_list) / len(recall_list)), 4) if recall_list else 0.0
    mean_mrr = calculate_mrr(rr_list)

    return EvaluateResponse(
        total_test_cases=len(request.test_cases),
        mean_precision_at_k=mean_p,
        mean_recall_at_k=mean_r,
        mean_reciprocal_rank=mean_mrr,
        results=results
    )
