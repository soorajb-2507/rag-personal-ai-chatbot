from datetime import datetime
from fastapi import APIRouter
from ..config import settings
from ..database import get_total_counts
from ..ml.embeddings import get_embedding_manager
from ..rag.pipeline import get_rag_pipeline
from ..models.schemas import HealthResponse

router = APIRouter(prefix="/health", tags=["Health"])


@router.get("", response_model=HealthResponse)
async def check_health():
    """System health check, database status, FAISS index stats, and Ollama connection."""
    total_docs, total_chunks = get_total_counts()
    emb_mgr = get_embedding_manager()
    pipeline = get_rag_pipeline()
    ollama_info = await pipeline.check_ollama_status()

    return HealthResponse(
        status="healthy",
        app_name=settings.APP_NAME,
        timestamp=datetime.utcnow().isoformat(),
        database_connected=True,
        total_documents=total_docs,
        total_chunks=total_chunks,
        embedding_model=settings.EMBEDDING_MODEL,
        embedding_device=emb_mgr.device,
        ollama_base_url=settings.OLLAMA_BASE_URL,
        ollama_model=settings.OLLAMA_MODEL,
        ollama_connected=ollama_info["connected"],
        ollama_model_available=ollama_info["model_available"],
        available_ollama_models=ollama_info["available_models"]
    )
