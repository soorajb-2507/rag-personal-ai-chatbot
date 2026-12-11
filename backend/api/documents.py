import os
import uuid
import logging
from pathlib import Path
from typing import Optional
from fastapi import APIRouter, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.concurrency import run_in_threadpool

from ..config import settings, UPLOADS_DIR
from ..database import (
    insert_document, get_document, get_all_documents, delete_document as db_delete_document,
    update_document_status, insert_chunks, get_chunks_by_document, get_total_counts
)
from ..document_processing.pdf_loader import load_pdf
from ..document_processing.docx_loader import load_docx
from ..document_processing.txt_loader import load_txt
from ..document_processing.pptx_loader import load_pptx
from ..document_processing.xlsx_loader import load_xlsx
from ..document_processing.csv_loader import load_csv
from ..document_processing.chunker import IntelligentChunker
from ..ml.embeddings import get_embedding_manager
from ..rag.vector_store import get_vector_store
from ..models.schemas import DocumentResponse, DocumentListResponse, DocumentDetailResponse, ChunkResponse

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/documents", tags=["Documents"])


def sanitize_filename(filename: str) -> str:
    """Sanitize filename to prevent directory traversal or unsafe chars."""
    basename = Path(filename).name
    clean = "".join(c for c in basename if c.isalnum() or c in "._- ")
    return clean.strip() or "uploaded_document"


def process_document_pipeline(doc_id: str, file_path: Path, filename: str, file_type: str):
    """
    Background worker to execute the full document ingestion pipeline:
    Extract → Clean → Chunk → Embed → Store in FAISS & SQLite.
    """
    try:
        ext = file_type.lower()
        if not ext.startswith("."):
            ext = "." + ext

        # 1. Text Extraction
        if ext == ".pdf":
            sections = load_pdf(file_path)
        elif ext == ".docx":
            sections = load_docx(file_path)
        elif ext == ".txt":
            sections = load_txt(file_path)
        elif ext == ".pptx":
            sections = load_pptx(file_path)
        elif ext in [".xlsx", ".xls"]:
            sections = load_xlsx(file_path)
        elif ext == ".csv":
            sections = load_csv(file_path)
        else:
            raise ValueError(f"Unsupported file format: {ext}")

        if not sections:
            raise ValueError("No text content could be extracted from this document.")

        # 2. Semantic Chunking
        chunker = IntelligentChunker()
        chunks = chunker.chunk_document_sections(
            doc_id=doc_id,
            doc_name=filename,
            file_type=ext.lstrip(".").upper(),
            sections=sections
        )

        if not chunks:
            raise ValueError("Document yielded 0 chunks after splitting.")

        # 3. Vector Embeddings
        chunk_texts = [c["chunk_text"] for c in chunks]
        emb_mgr = get_embedding_manager()
        embeddings = emb_mgr.embed_documents(chunk_texts)

        # 4. Store in FAISS
        vector_store = get_vector_store()
        vector_store.add_chunks(chunks, embeddings)

        # 5. Store chunks in SQLite
        insert_chunks(chunks)

        # 6. Mark document ready
        update_document_status(doc_id, status="ready", chunk_count=len(chunks))
        logger.info(f"Successfully processed document '{filename}' ({len(chunks)} chunks).")

    except Exception as e:
        logger.error(f"Error processing document {doc_id} ({filename}): {e}", exc_info=True)
        update_document_status(doc_id, status="error", error_message=str(e))


@router.post("/upload", response_model=DocumentResponse)
async def upload_document(file: UploadFile = File(...)):
    """
    Upload and ingest a document into the personal knowledge base.
    Supported types: PDF, DOCX, TXT, PPTX, XLSX, CSV.
    """
    # 1. Validate extension
    filename = sanitize_filename(file.filename or "document")
    ext = Path(filename).suffix.lower()

    if ext not in settings.ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{ext}'. Allowed: {', '.join(sorted(settings.ALLOWED_EXTENSIONS))}"
        )

    # 2. Save file
    doc_id = str(uuid.uuid4())
    save_filename = f"{doc_id}_{filename}"
    save_path = UPLOADS_DIR / save_filename

    contents = await file.read()
    file_size = len(contents)

    max_bytes = settings.MAX_FILE_SIZE_MB * 1024 * 1024
    if file_size > max_bytes:
        raise HTTPException(
            status_code=400,
            detail=f"File exceeds maximum allowed size of {settings.MAX_FILE_SIZE_MB}MB."
        )

    if file_size == 0:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    with open(save_path, "wb") as f:
        f.write(contents)

    # 3. Create database entry
    doc_record = insert_document(
        doc_id=doc_id,
        filename=filename,
        file_type=ext.lstrip(".").upper(),
        file_size=file_size,
        file_path=str(save_path),
        chunk_count=0,
        status="processing"
    )

    # 4. Run processing in worker thread so FastAPI event loop stays responsive
    await run_in_threadpool(
        process_document_pipeline,
        doc_id=doc_id,
        file_path=save_path,
        filename=filename,
        file_type=ext
    )

    updated_doc = get_document(doc_id)
    if not updated_doc:
        raise HTTPException(status_code=500, detail="Document could not be retrieved after processing.")

    return DocumentResponse(**updated_doc)


@router.get("", response_model=DocumentListResponse)
async def list_documents():
    """List all uploaded documents in the knowledge base."""
    docs = get_all_documents()
    total_docs, total_chunks = get_total_counts()
    return DocumentListResponse(
        documents=[DocumentResponse(**d) for d in docs],
        total_count=total_docs,
        total_chunks=total_chunks
    )


@router.get("/{document_id}", response_model=DocumentDetailResponse)
async def get_document_details(document_id: str):
    """Retrieve metadata and all chunks for a specific document."""
    doc = get_document(document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")

    chunks_data = get_chunks_by_document(document_id)
    chunk_models = [
        ChunkResponse(
            id=c["id"],
            document_id=c["document_id"],
            document_name=c.get("document_name", doc["filename"]),
            chunk_index=c["chunk_index"],
            chunk_text=c["chunk_text"],
            page_number=c.get("page_number"),
            section=c.get("section"),
            file_type=c["file_type"],
            word_count=c["word_count"]
        )
        for c in chunks_data
    ]

    return DocumentDetailResponse(
        **doc,
        chunks=chunk_models
    )


@router.get("/{document_id}/chunks", response_model=list[ChunkResponse])
async def get_document_chunks(document_id: str):
    """Retrieve all chunks for a document."""
    doc = get_document(document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")

    chunks_data = get_chunks_by_document(document_id)
    return [
        ChunkResponse(
            id=c["id"],
            document_id=c["document_id"],
            document_name=c.get("document_name", doc["filename"]),
            chunk_index=c["chunk_index"],
            chunk_text=c["chunk_text"],
            page_number=c.get("page_number"),
            section=c.get("section"),
            file_type=c["file_type"],
            word_count=c["word_count"]
        )
        for c in chunks_data
    ]


@router.delete("/{document_id}")
async def delete_document_by_id(document_id: str):
    """Delete a document, its chunks from SQLite, its vectors from FAISS, and the file from disk."""
    doc = get_document(document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")

    # 1. Remove from FAISS in threadpool
    vector_store = get_vector_store()
    await run_in_threadpool(vector_store.delete_document, document_id)

    # 2. Remove file from disk
    file_path = Path(doc.get("file_path", ""))
    if file_path.exists():
        try:
            os.remove(file_path)
        except Exception as e:
            logger.warning(f"Could not delete physical file {file_path}: {e}")

    # 3. Remove from SQLite
    db_delete_document(document_id)

    return {"status": "success", "message": f"Document '{doc['filename']}' deleted successfully."}
