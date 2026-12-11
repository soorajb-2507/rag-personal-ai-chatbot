from fastapi import APIRouter, HTTPException
from ..database import (
    create_conversation as db_create_conv,
    get_conversation as db_get_conv,
    get_all_conversations as db_get_all_convs,
    update_conversation_title as db_update_title,
    delete_conversation as db_delete_conv,
    get_conversation_messages as db_get_messages,
    clear_conversation_messages as db_clear_messages
)
from ..models.schemas import (
    ConversationResponse,
    ConversationDetailResponse,
    ConversationCreate,
    MessageResponse
)

router = APIRouter(prefix="/conversations", tags=["Conversations"])


@router.get("", response_model=list[ConversationResponse])
async def list_conversations():
    """List all conversations ordered by recent activity."""
    convs = db_get_all_convs()
    return [ConversationResponse(**c) for c in convs]


@router.post("", response_model=ConversationResponse)
async def create_new_conversation(body: ConversationCreate = ConversationCreate()):
    """Create a new conversation thread."""
    conv = db_create_conv(title=body.title or "New Conversation")
    return ConversationResponse(**conv)


@router.get("/{conversation_id}", response_model=ConversationDetailResponse)
async def get_conversation_detail(conversation_id: str):
    """Get conversation details and full message history."""
    conv = db_get_conv(conversation_id)
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found.")

    msgs = db_get_messages(conversation_id)
    msg_models = [MessageResponse(**m) for m in msgs]

    return ConversationDetailResponse(
        **conv,
        messages=msg_models
    )


@router.patch("/{conversation_id}")
async def update_conversation(conversation_id: str, body: ConversationCreate):
    """Update conversation title."""
    conv = db_get_conv(conversation_id)
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found.")

    db_update_title(conversation_id, body.title or "Untitled")
    updated = db_get_conv(conversation_id)
    return ConversationResponse(**updated)


@router.delete("/{conversation_id}")
async def delete_conversation_by_id(conversation_id: str):
    """Delete a conversation and all its messages."""
    deleted = db_delete_conv(conversation_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    return {"status": "success", "message": "Conversation deleted."}


@router.post("/{conversation_id}/clear")
async def clear_messages(conversation_id: str):
    """Clear all messages inside a conversation thread."""
    conv = db_get_conv(conversation_id)
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found.")

    db_clear_messages(conversation_id)
    return {"status": "success", "message": "Conversation messages cleared."}
