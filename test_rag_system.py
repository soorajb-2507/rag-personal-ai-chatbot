"""
Automated End-to-End Verification Test Script for Personal AI RAG System
Tests ML embeddings, FAISS vector search, document processing, database, and FastAPI endpoints.
"""
import os
import sys
import tempfile
from pathlib import Path

# Set UTF-8 encoding for stdout/stderr on Windows
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent))

def run_tests():
    print("=" * 65)
    print("  RUNNING PERSONAL AI RAG VERIFICATION TESTS")
    print("=" * 65)

    # 1. Test Database Initialization
    print("\n[Test 1] Testing SQLite Database Initialization & CRUD...")
    from backend.database import (
        init_db, insert_document, get_document, get_all_documents,
        insert_chunks, get_chunks_by_document, create_conversation,
        insert_message, get_conversation_messages, delete_document
    )
    init_db()
    test_doc_id = "test_doc_001"
    insert_document(
        doc_id=test_doc_id,
        filename="ai_architecture_test.txt",
        file_type="TXT",
        file_size=1024,
        file_path="backend/data/uploads/test.txt",
        chunk_count=2,
        status="ready"
    )
    doc = get_document(test_doc_id)
    assert doc is not None, "Failed to get inserted document"
    assert doc["filename"] == "ai_architecture_test.txt"
    print("  [PASS] Document insert & retrieval passed.")

    # 2. Test Document Loaders & Chunking
    print("\n[Test 2] Testing Intelligent Chunker...")
    from backend.document_processing.chunker import IntelligentChunker
    chunker = IntelligentChunker(chunk_size=50, chunk_overlap=10)
    sample_sections = [
        {
            "text": "Retrieval-Augmented Generation (RAG) combines search with language models.\n\n"
                    "FAISS enables high-performance vector indexing for fast semantic retrieval.\n\n"
                    "Sentence Transformers generate dense mathematical embeddings of text passages.",
            "page_number": 1,
            "section": "Introduction"
        }
    ]
    chunks = chunker.chunk_document_sections(
        doc_id=test_doc_id,
        doc_name="ai_architecture_test.txt",
        file_type="TXT",
        sections=sample_sections
    )
    assert len(chunks) > 0, "Chunking yielded 0 chunks"
    print(f"  [PASS] Chunker produced {len(chunks)} semantic chunks with metadata.")

    # 3. Test Sentence Transformers Embeddings
    print("\n[Test 3] Testing Sentence-Transformers Embedding Manager...")
    from backend.ml.embeddings import get_embedding_manager
    emb_mgr = get_embedding_manager()
    sample_texts = [c["chunk_text"] for c in chunks]
    embeddings = emb_mgr.embed_documents(sample_texts)
    assert embeddings.shape[0] == len(sample_texts), f"Expected {len(sample_texts)} embeddings"
    assert embeddings.shape[1] == 384, f"Expected 384 dimensions, got {embeddings.shape[1]}"
    print(f"  [PASS] Generated {embeddings.shape[0]} embeddings of shape {embeddings.shape} on device: {emb_mgr.device}.")

    query = "How does vector similarity search work in FAISS?"
    q_emb = emb_mgr.embed_query(query)
    assert q_emb.shape[0] == 384, "Query embedding dimension mismatch"
    print("  [PASS] Generated query embedding successfully.")

    # 4. Test FAISS Vector Store
    print("\n[Test 4] Testing FAISS Vector Store Indexing & Search...")
    from backend.rag.vector_store import get_vector_store
    vs = get_vector_store()
    vs.add_chunks(chunks, embeddings)
    assert vs.total_chunks >= len(chunks), "FAISS chunk count incorrect"

    search_results = vs.search(q_emb, top_k=2, threshold=0.1)
    assert len(search_results) > 0, "FAISS search returned 0 results"
    top_chunk, score = search_results[0]
    print(f"  [PASS] FAISS search retrieved top chunk with cosine similarity score: {score:.4f}")

    # 5. Test Cosine Similarity & Information Retrieval Metrics
    print("\n[Test 5] Testing Cosine Similarity & IR Evaluation Metrics...")
    from backend.ml.similarity import (
        compute_cosine_similarity, calculate_precision_at_k,
        calculate_recall_at_k, calculate_reciprocal_rank, calculate_mrr
    )
    scores = compute_cosine_similarity(q_emb, embeddings)
    assert len(scores) == len(embeddings)
    p_k = calculate_precision_at_k(["report.pdf", "notes.txt"], ["report.pdf"], k=2)
    r_k = calculate_recall_at_k(["report.pdf", "notes.txt"], ["report.pdf"], k=2)
    rr = calculate_reciprocal_rank(["notes.txt", "report.pdf"], ["report.pdf"])
    mrr = calculate_mrr([rr, 1.0])
    assert p_k == 0.5
    assert r_k == 1.0
    assert rr == 0.5
    print(f"  [PASS] Metrics verified: P@2={p_k}, R@2={r_k}, RR={rr}, MRR={mrr}")

    # 6. Test FastAPI App & Endpoints via TestClient
    print("\n[Test 6] Testing FastAPI REST Endpoints via TestClient...")
    # pyrefly: ignore [missing-import]
    from fastapi.testclient import TestClient
    from backend.main import app

    client = TestClient(app)

    # /api/health
    resp = client.get("/api/health")
    assert resp.status_code == 200, f"Health check failed: {resp.text}"
    health_data = resp.json()
    assert health_data["status"] == "healthy"
    print(f"  [PASS] GET /api/health passed: status={health_data['status']}, total_chunks={health_data['total_chunks']}")

    # /api/documents
    resp = client.get("/api/documents")
    assert resp.status_code == 200
    docs_data = resp.json()
    assert "documents" in docs_data
    print(f"  [PASS] GET /api/documents passed: {len(docs_data['documents'])} documents listed.")

    # /api/settings
    resp = client.get("/api/settings")
    assert resp.status_code == 200
    print("  [PASS] GET /api/settings passed.")

    # /api/rag/debug
    resp = client.post("/api/rag/debug", json={"query": "What is FAISS?", "top_k": 3})
    assert resp.status_code == 200
    debug_data = resp.json()
    assert "query_embedding_sample" in debug_data
    assert "retrieved_chunks" in debug_data
    print(f"  [PASS] POST /api/rag/debug passed: retrieved {debug_data['retrieved_count']} chunks.")

    # /api/chat (sync)
    resp = client.post("/api/chat", json={"message": "What is RAG?", "stream": False})
    assert resp.status_code == 200
    chat_data = resp.json()
    assert "content" in chat_data
    assert "sources" in chat_data
    print(f"  [PASS] POST /api/chat (sync) passed: generated response with {len(chat_data['sources'])} sources.")

    # Clean up test document
    delete_document(test_doc_id)
    vs.delete_document(test_doc_id)

    print("\n" + "=" * 65)
    print("  ALL VERIFICATION TESTS PASSED SUCCESSFULLY!")
    print("=" * 65)


if __name__ == "__main__":
    run_tests()
