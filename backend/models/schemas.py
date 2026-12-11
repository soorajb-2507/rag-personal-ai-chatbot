from datetime import datetime
from typing import Optional, Any
from pydantic import BaseModel, Field


# -------------------------------------------------------------
# Document Schemas
# -------------------------------------------------------------
class ChunkResponse(BaseModel):
    id: str
    document_id: str
    document_name: str
    chunk_index: int
    chunk_text: str
    page_number: Optional[int] = None
    section: Optional[str] = None
    file_type: str
    word_count: int = 0


class DocumentResponse(BaseModel):
    id: str
    filename: str
    file_type: str
    file_size_bytes: int
    upload_date: str
    chunk_count: int
    status: str
    error_message: Optional[str] = None


class DocumentListResponse(BaseModel):
    documents: list[DocumentResponse]
    total_count: int
    total_chunks: int


class DocumentDetailResponse(DocumentResponse):
    chunks: list[ChunkResponse] = []


# -------------------------------------------------------------
# Conversation & Message Schemas
# -------------------------------------------------------------
class SourceCitation(BaseModel):
    chunk_id: str
    document_id: str
    document_name: str
    file_type: str
    page_number: Optional[int] = None
    section: Optional[str] = None
    similarity_score: float
    snippet: str


class MessageResponse(BaseModel):
    id: str
    conversation_id: str
    role: str  # 'user', 'assistant', 'system'
    content: str
    sources: list[SourceCitation] = []
    created_at: str
    metrics: Optional[dict[str, Any]] = None


class ConversationResponse(BaseModel):
    id: str
    title: str
    created_at: str
    updated_at: str
    message_count: int = 0
    last_message: Optional[str] = None


class ConversationDetailResponse(ConversationResponse):
    messages: list[MessageResponse] = []


class ConversationCreate(BaseModel):
    title: Optional[str] = "New Conversation"


# -------------------------------------------------------------
# Chat Request & Response
# -------------------------------------------------------------
class ChatRequest(BaseModel):
    conversation_id: Optional[str] = None
    message: str = Field(..., min_length=1, description="User question or prompt")
    stream: bool = Field(default=True, description="Whether to stream the response via SSE")
    top_k: Optional[int] = None
    similarity_threshold: Optional[float] = None
    use_rag: bool = Field(default=True, description="Whether to perform RAG retrieval")
    regenerate: bool = Field(default=False, description="Regenerate response without duplicating the last user message")


class ChatResponse(BaseModel):
    conversation_id: str
    message_id: str
    role: str = "assistant"
    content: str
    sources: list[SourceCitation] = []
    used_rag: bool = True
    context_chunks_count: int = 0
    duration_seconds: float = 0.0
    ollama_model: str = ""
    ollama_connected: bool = True


# -------------------------------------------------------------
# Settings Schemas
# -------------------------------------------------------------
class SettingsModel(BaseModel):
    ollama_base_url: str
    ollama_model: str
    embedding_model: str
    top_k: int
    similarity_threshold: float
    chunk_size: int
    chunk_overlap: int
    max_history_messages: int
    available_ollama_models: list[str] = []
    ollama_status: str = "unknown"


class SettingsUpdate(BaseModel):
    ollama_base_url: Optional[str] = None
    ollama_model: Optional[str] = None
    top_k: Optional[int] = Field(default=None, ge=1, le=20)
    similarity_threshold: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    chunk_size: Optional[int] = Field(default=None, ge=100, le=4000)
    chunk_overlap: Optional[int] = Field(default=None, ge=0, le=500)
    max_history_messages: Optional[int] = Field(default=None, ge=0, le=50)


# -------------------------------------------------------------
# Developer / Debug & Evaluation Schemas
# -------------------------------------------------------------
class DebugChunkDetail(BaseModel):
    chunk_id: str
    document_name: str
    page_number: Optional[int] = None
    section: Optional[str] = None
    similarity_score: float
    raw_text: str


class DebugRAGRequest(BaseModel):
    query: str
    top_k: Optional[int] = None
    similarity_threshold: Optional[float] = None


class DebugRAGResponse(BaseModel):
    query: str
    query_embedding_sample: list[float]  # First 10 dimensions for inspection
    embedding_dimension: int
    retrieved_chunks: list[DebugChunkDetail]
    retrieved_count: int
    constructed_context: str
    constructed_system_prompt: str
    llm_prompt: str
    llm_response: Optional[str] = None
    generation_time_ms: float = 0.0


class EvaluateItem(BaseModel):
    question: str
    expected_doc_names: list[str] = []
    expected_keywords: list[str] = []


class EvaluateRequest(BaseModel):
    test_cases: list[EvaluateItem]
    top_k: Optional[int] = 5


class TestCaseEvaluationResult(BaseModel):
    question: str
    retrieved_docs: list[str]
    retrieved_chunks_count: int
    precision_at_k: float
    recall_at_k: float
    reciprocal_rank: float
    similarity_scores: list[float]
    sample_answer: Optional[str] = None


class EvaluateResponse(BaseModel):
    total_test_cases: int
    mean_precision_at_k: float
    mean_recall_at_k: float
    mean_reciprocal_rank: float
    results: list[TestCaseEvaluationResult]


# -------------------------------------------------------------
# Health & Status Schemas
# -------------------------------------------------------------
class HealthResponse(BaseModel):
    status: str
    app_name: str
    timestamp: str
    database_connected: bool
    total_documents: int
    total_chunks: int
    embedding_model: str
    embedding_device: str
    ollama_base_url: str
    ollama_model: str
    ollama_connected: bool
    ollama_model_available: bool = False
    available_ollama_models: list[str]
