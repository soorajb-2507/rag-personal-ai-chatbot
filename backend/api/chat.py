import json
import logging
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from ..config import settings
from ..database import (
    create_conversation as db_create_conv,
    get_conversation as db_get_conv,
    update_conversation_title as db_update_title,
    insert_message as db_insert_message,
    get_conversation_messages as db_get_messages,
    delete_message as db_delete_message
)
from ..rag.pipeline import get_rag_pipeline
from ..models.schemas import ChatRequest, ChatResponse, SourceCitation

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/chat", tags=["Chat"])


@router.post("", response_model=None)
async def chat_endpoint(request: ChatRequest):
    """
    Primary chat endpoint.
    Supports Server-Sent Events (SSE) streaming (`stream: true`) or standard JSON (`stream: false`).
    """
    pipeline = get_rag_pipeline()

    # 1. Resolve or create conversation
    conv_id = request.conversation_id
    if not conv_id:
        new_conv = db_create_conv(title=request.message[:40].strip() or "New Conversation")
        conv_id = new_conv["id"]
    else:
        existing_conv = db_get_conv(conv_id)
        if not existing_conv:
            new_conv = db_create_conv(title=request.message[:40].strip() or "New Conversation")
            conv_id = new_conv["id"]
        elif existing_conv["title"] in ["New Conversation", "Untitled"]:
            # Auto-title on first question
            db_update_title(conv_id, request.message[:40].strip())

    # 2. Retrieve past conversation history for conversational context
    history = db_get_messages(conv_id, limit=settings.MAX_HISTORY_MESSAGES)

    # 3. Store user message in DB (unless regenerating an existing turn)
    user_msg = None
    if request.regenerate and history:
        if history[-1]["role"] == "assistant":
            db_delete_message(history[-1]["id"])
            history = history[:-1]
        if history and history[-1]["role"] == "user":
            user_msg = history[-1]
            # Exclude the current turn's user message from history so it isn't duplicated in prompt
            history = history[:-1]

    if user_msg is None:
        user_msg = db_insert_message(
            conversation_id=conv_id,
            role="user",
            content=request.message
        )

    if request.stream:
        # Stream response via SSE
        async def event_generator():
            full_assistant_tokens = []
            collected_sources = []
            metrics = {}

            # First emit conversation_id and user_msg_id so client has full tracking
            init_header = {
                "event": "start",
                "conversation_id": conv_id,
                "user_message_id": user_msg["id"]
            }
            yield f"data: {json.dumps(init_header)}\n\n"

            async for sse_chunk in pipeline.stream_response(
                query=request.message,
                conversation_history=history,
                top_k=request.top_k,
                threshold=request.similarity_threshold,
                use_rag=request.use_rag
            ):
                yield sse_chunk

                # Parse chunk to collect final output for DB save
                if sse_chunk.startswith("data: "):
                    try:
                        raw_json = sse_chunk[6:].strip()
                        if raw_json:
                            payload = json.loads(raw_json)
                            evt = payload.get("event")
                            if evt == "token":
                                full_assistant_tokens.append(payload.get("token", ""))
                            elif evt == "meta":
                                collected_sources = payload.get("sources", [])
                            elif evt == "done":
                                metrics["duration_seconds"] = payload.get("duration_seconds")
                                metrics["ollama_connected"] = payload.get("ollama_connected")
                    except Exception:
                        pass

            # Save completed assistant response to SQLite
            final_content = "".join(full_assistant_tokens).strip()
            if final_content:
                db_insert_message(
                    conversation_id=conv_id,
                    role="assistant",
                    content=final_content,
                    sources=collected_sources,
                    metrics=metrics
                )

        return StreamingResponse(
            event_generator(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no"
            }
        )

    # Synchronous response
    result = await pipeline.generate_response_sync(
        query=request.message,
        conversation_history=history,
        top_k=request.top_k,
        threshold=request.similarity_threshold,
        use_rag=request.use_rag
    )

    # Save assistant message
    asst_msg = db_insert_message(
        conversation_id=conv_id,
        role="assistant",
        content=result["content"],
        sources=[s.dict() for s in result["sources"]],
        metrics={
            "duration_seconds": result["duration_seconds"],
            "ollama_connected": result["ollama_connected"]
        }
    )

    return ChatResponse(
        conversation_id=conv_id,
        message_id=asst_msg["id"],
        role="assistant",
        content=result["content"],
        sources=result["sources"],
        used_rag=result["used_rag"],
        context_chunks_count=result["context_chunks_count"],
        duration_seconds=result["duration_seconds"],
        ollama_model=result["ollama_model"],
        ollama_connected=result["ollama_connected"]
    )
