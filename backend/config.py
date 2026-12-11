import os
from pathlib import Path
from pydantic_settings import BaseSettings
from pydantic import Field

# Base directories
BASE_DIR = Path(__file__).resolve().parent
ROOT_DIR = BASE_DIR.parent
DATA_DIR = BASE_DIR / "data"
UPLOADS_DIR = DATA_DIR / "uploads"
VECTOR_STORE_DIR = DATA_DIR / "vector_store"
DATABASE_DIR = DATA_DIR / "database"

# Ensure data directories exist
for directory in [DATA_DIR, UPLOADS_DIR, VECTOR_STORE_DIR, DATABASE_DIR]:
    directory.mkdir(parents=True, exist_ok=True)


class Settings(BaseSettings):
    """Application settings loaded from environment or defaults."""
    APP_NAME: str = "Personal AI Knowledge Assistant"
    API_V1_PREFIX: str = "/api"
    DEBUG: bool = False

    # Ollama Local LLM Configuration
    OLLAMA_BASE_URL: str = Field(default="http://localhost:11434", description="Base URL for Ollama API")
    OLLAMA_MODEL: str = Field(default="llama3.2", description="Local LLM model tag in Ollama")
    OLLAMA_REQUEST_TIMEOUT: float = Field(default=120.0, description="Ollama API request timeout in seconds")

    # Embedding Model Configuration
    EMBEDDING_MODEL: str = Field(default="sentence-transformers/all-MiniLM-L6-v2", description="HuggingFace model for embeddings")
    EMBEDDING_DIMENSION: int = Field(default=384, description="Embedding dimension for all-MiniLM-L6-v2")

    # RAG Retrieval Configuration
    TOP_K: int = Field(default=5, description="Number of relevant chunks to retrieve")
    SIMILARITY_THRESHOLD: float = Field(default=0.30, description="Minimum cosine similarity score (0.0 to 1.0) to include chunk")
    CHUNK_SIZE: int = Field(default=700, description="Target chunk size in words/tokens")
    CHUNK_OVERLAP: int = Field(default=120, description="Overlap between consecutive chunks")

    # Conversation & Safety Settings
    MAX_HISTORY_MESSAGES: int = Field(default=10, description="Maximum past conversation messages to include in LLM context")
    MAX_FILE_SIZE_MB: int = Field(default=50, description="Maximum allowed file upload size in Megabytes")
    ALLOWED_EXTENSIONS: set[str] = {".pdf", ".docx", ".txt", ".pptx", ".xlsx", ".csv"}

    # Database
    DATABASE_PATH: Path = DATABASE_DIR / "knowledge_base.db"
    FAISS_INDEX_PATH: Path = VECTOR_STORE_DIR / "faiss_index.bin"
    FAISS_METADATA_PATH: Path = VECTOR_STORE_DIR / "chunks_metadata.json"

    class Config:
        env_file = ROOT_DIR / ".env"
        env_file_encoding = "utf-8"
        extra = "allow"


# Global settings singleton
settings = Settings()
