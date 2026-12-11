import logging
from fastapi import APIRouter
from ..config import settings
from ..rag.pipeline import get_rag_pipeline
from ..models.schemas import SettingsModel, SettingsUpdate

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/settings", tags=["Settings"])


@router.get("", response_model=SettingsModel)
async def get_current_settings():
    """Retrieve current system configuration and available Ollama models."""
    pipeline = get_rag_pipeline()
    ollama_info = await pipeline.check_ollama_status()

    if not ollama_info.get("connected"):
        ollama_status = "offline"
    elif not ollama_info.get("model_available"):
        ollama_status = "model_missing"
    else:
        ollama_status = "connected"

    return SettingsModel(
        ollama_base_url=settings.OLLAMA_BASE_URL,
        ollama_model=settings.OLLAMA_MODEL,
        embedding_model=settings.EMBEDDING_MODEL,
        top_k=settings.TOP_K,
        similarity_threshold=settings.SIMILARITY_THRESHOLD,
        chunk_size=settings.CHUNK_SIZE,
        chunk_overlap=settings.CHUNK_OVERLAP,
        max_history_messages=settings.MAX_HISTORY_MESSAGES,
        available_ollama_models=ollama_info.get("available_models", []),
        ollama_status=ollama_status
    )


@router.post("", response_model=SettingsModel)
async def update_settings(update: SettingsUpdate):
    """Update runtime configuration parameters."""
    if update.ollama_base_url is not None:
        settings.OLLAMA_BASE_URL = update.ollama_base_url.strip()
    if update.ollama_model is not None:
        settings.OLLAMA_MODEL = update.ollama_model.strip()
    if update.top_k is not None:
        settings.TOP_K = update.top_k
    if update.similarity_threshold is not None:
        settings.SIMILARITY_THRESHOLD = update.similarity_threshold
    if update.chunk_size is not None:
        settings.CHUNK_SIZE = update.chunk_size
    if update.chunk_overlap is not None:
        settings.CHUNK_OVERLAP = update.chunk_overlap
    if update.max_history_messages is not None:
        settings.MAX_HISTORY_MESSAGES = update.max_history_messages

    logger.info(f"Updated runtime settings: top_k={settings.TOP_K}, model={settings.OLLAMA_MODEL}, threshold={settings.SIMILARITY_THRESHOLD}")
    return await get_current_settings()
