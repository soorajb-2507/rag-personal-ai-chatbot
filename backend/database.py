import sqlite3
import json
import uuid
from datetime import datetime
from contextlib import contextmanager
from typing import Optional, Any
from .config import settings


@contextmanager
def get_db_connection():
    """Context manager yielding a SQLite connection with Row factory."""
    conn = sqlite3.connect(str(settings.DATABASE_PATH), timeout=30.0)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


def init_db():
    """Initialize database tables and indexes."""
    with get_db_connection() as conn:
        cursor = conn.cursor()

        # Documents table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS documents (
                id TEXT PRIMARY KEY,
                filename TEXT NOT NULL,
                file_type TEXT NOT NULL,
                file_size_bytes INTEGER NOT NULL DEFAULT 0,
                file_path TEXT NOT NULL,
                upload_date TEXT NOT NULL,
                chunk_count INTEGER NOT NULL DEFAULT 0,
                status TEXT NOT NULL DEFAULT 'processing',
                error_message TEXT
            )
        """)

        # Chunks table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS chunks (
                id TEXT PRIMARY KEY,
                document_id TEXT NOT NULL,
                chunk_index INTEGER NOT NULL,
                chunk_text TEXT NOT NULL,
                page_number INTEGER,
                section TEXT,
                file_type TEXT NOT NULL,
                word_count INTEGER NOT NULL DEFAULT 0,
                FOREIGN KEY (document_id) REFERENCES documents (id) ON DELETE CASCADE
            )
        """)

        # Conversations table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS conversations (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL DEFAULT 'New Conversation',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)

        # Messages table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id TEXT PRIMARY KEY,
                conversation_id TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                sources_json TEXT,
                metrics_json TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY (conversation_id) REFERENCES conversations (id) ON DELETE CASCADE
            )
        """)

        # Indexes for fast querying
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_chunks_document_id ON chunks (document_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_messages_conversation_id ON messages (conversation_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_conversations_updated_at ON conversations (updated_at DESC)")

        conn.commit()


# -------------------------------------------------------------
# Document Operations
# -------------------------------------------------------------
def insert_document(doc_id: str, filename: str, file_type: str, file_size: int, file_path: str, chunk_count: int = 0, status: str = "ready") -> dict:
    now = datetime.utcnow().isoformat()
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT OR REPLACE INTO documents (id, filename, file_type, file_size_bytes, file_path, upload_date, chunk_count, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (doc_id, filename, file_type, file_size, file_path, now, chunk_count, status))
        conn.commit()
    return get_document(doc_id)


def update_document_status(doc_id: str, status: str, chunk_count: Optional[int] = None, error_message: Optional[str] = None):
    with get_db_connection() as conn:
        cursor = conn.cursor()
        if chunk_count is not None:
            cursor.execute("""
                UPDATE documents SET status = ?, chunk_count = ?, error_message = ? WHERE id = ?
            """, (status, chunk_count, error_message, doc_id))
        else:
            cursor.execute("""
                UPDATE documents SET status = ?, error_message = ? WHERE id = ?
            """, (status, error_message, doc_id))
        conn.commit()


def get_document(doc_id: str) -> Optional[dict]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM documents WHERE id = ?", (doc_id,))
        row = cursor.fetchone()
        return dict(row) if row else None


def get_all_documents() -> list[dict]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM documents ORDER BY upload_date DESC")
        rows = cursor.fetchall()
        return [dict(r) for r in rows]


def delete_document(doc_id: str) -> bool:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM chunks WHERE document_id = ?", (doc_id,))
        cursor.execute("DELETE FROM documents WHERE id = ?", (doc_id,))
        deleted = cursor.rowcount > 0
        conn.commit()
        return deleted


# -------------------------------------------------------------
# Chunk Operations
# -------------------------------------------------------------
def insert_chunks(chunks_data: list[dict]):
    """Batch insert chunks into SQLite."""
    if not chunks_data:
        return
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.executemany("""
            INSERT OR REPLACE INTO chunks (id, document_id, chunk_index, chunk_text, page_number, section, file_type, word_count)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, [
            (
                c["id"],
                c["document_id"],
                c["chunk_index"],
                c["chunk_text"],
                c.get("page_number"),
                c.get("section"),
                c["file_type"],
                len(c["chunk_text"].split())
            )
            for c in chunks_data
        ])
        conn.commit()


def get_chunks_by_document(doc_id: str) -> list[dict]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT c.*, d.filename as document_name
            FROM chunks c
            JOIN documents d ON c.document_id = d.id
            WHERE c.document_id = ?
            ORDER BY c.chunk_index ASC
        """, (doc_id,))
        rows = cursor.fetchall()
        return [dict(r) for r in rows]


def get_chunks_by_ids(chunk_ids: list[str]) -> list[dict]:
    if not chunk_ids:
        return []
    placeholders = ",".join("?" for _ in chunk_ids)
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(f"""
            SELECT c.*, d.filename as document_name
            FROM chunks c
            JOIN documents d ON c.document_id = d.id
            WHERE c.id IN ({placeholders})
        """, chunk_ids)
        rows = cursor.fetchall()
        # Keep original order of chunk_ids
        chunks_map = {row["id"]: dict(row) for row in rows}
        return [chunks_map[cid] for cid in chunk_ids if cid in chunks_map]


def get_all_chunks() -> list[dict]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT c.*, d.filename as document_name
            FROM chunks c
            JOIN documents d ON c.document_id = d.id
            ORDER BY c.document_id, c.chunk_index ASC
        """)
        rows = cursor.fetchall()
        return [dict(r) for r in rows]


def get_total_counts() -> tuple[int, int]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM documents")
        total_docs = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM chunks")
        total_chunks = cursor.fetchone()[0]
        return total_docs, total_chunks


# -------------------------------------------------------------
# Conversation Operations
# -------------------------------------------------------------
def create_conversation(title: str = "New Conversation") -> dict:
    conv_id = str(uuid.uuid4())
    now = datetime.utcnow().isoformat()
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO conversations (id, title, created_at, updated_at)
            VALUES (?, ?, ?, ?)
        """, (conv_id, title, now, now))
        conn.commit()
    return get_conversation(conv_id)


def get_conversation(conv_id: str) -> Optional[dict]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT c.*,
                   COUNT(m.id) as message_count,
                   (SELECT content FROM messages WHERE conversation_id = c.id ORDER BY created_at DESC LIMIT 1) as last_message
            FROM conversations c
            LEFT JOIN messages m ON c.id = m.conversation_id
            WHERE c.id = ?
            GROUP BY c.id
        """, (conv_id,))
        row = cursor.fetchone()
        return dict(row) if row else None


def get_all_conversations() -> list[dict]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT c.*,
                   COUNT(m.id) as message_count,
                   (SELECT content FROM messages WHERE conversation_id = c.id ORDER BY created_at DESC LIMIT 1) as last_message
            FROM conversations c
            LEFT JOIN messages m ON c.id = m.conversation_id
            GROUP BY c.id
            ORDER BY c.updated_at DESC
        """)
        rows = cursor.fetchall()
        return [dict(r) for r in rows]


def update_conversation_title(conv_id: str, title: str):
    now = datetime.utcnow().isoformat()
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE conversations SET title = ?, updated_at = ? WHERE id = ?
        """, (title, now, conv_id))
        conn.commit()


def delete_conversation(conv_id: str) -> bool:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM messages WHERE conversation_id = ?", (conv_id,))
        cursor.execute("DELETE FROM conversations WHERE id = ?", (conv_id,))
        deleted = cursor.rowcount > 0
        conn.commit()
        return deleted


# -------------------------------------------------------------
# Message Operations
# -------------------------------------------------------------
def insert_message(
    conversation_id: str,
    role: str,
    content: str,
    sources: Optional[list[dict]] = None,
    metrics: Optional[dict] = None
) -> dict:
    msg_id = str(uuid.uuid4())
    now = datetime.utcnow().isoformat()
    sources_json = json.dumps(sources) if sources else None
    metrics_json = json.dumps(metrics) if metrics else None

    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO messages (id, conversation_id, role, content, sources_json, metrics_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (msg_id, conversation_id, role, content, sources_json, metrics_json, now))

        # Update conversation's updated_at timestamp
        cursor.execute("""
            UPDATE conversations SET updated_at = ? WHERE id = ?
        """, (now, conversation_id))

        conn.commit()

    return {
        "id": msg_id,
        "conversation_id": conversation_id,
        "role": role,
        "content": content,
        "sources": sources or [],
        "metrics": metrics or {},
        "created_at": now
    }


def get_conversation_messages(conversation_id: str, limit: Optional[int] = None) -> list[dict]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        if limit:
            cursor.execute("""
                SELECT id, conversation_id, role, content, sources_json, metrics_json, created_at FROM (
                    SELECT *, rowid AS _msg_rowid FROM messages WHERE conversation_id = ? ORDER BY created_at DESC, rowid DESC LIMIT ?
                ) ORDER BY created_at ASC, _msg_rowid ASC
            """, (conversation_id, limit))
        else:
            cursor.execute("""
                SELECT * FROM messages WHERE conversation_id = ? ORDER BY created_at ASC, rowid ASC
            """, (conversation_id,))

        rows = cursor.fetchall()
        messages = []
        for r in rows:
            m = dict(r)
            m["sources"] = json.loads(m["sources_json"]) if m.get("sources_json") else []
            m["metrics"] = json.loads(m["metrics_json"]) if m.get("metrics_json") else {}
            messages.append(m)
        return messages


def delete_message(msg_id: str) -> bool:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM messages WHERE id = ?", (msg_id,))
        deleted = cursor.rowcount > 0
        conn.commit()
        return deleted


def clear_conversation_messages(conversation_id: str):
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM messages WHERE conversation_id = ?", (conversation_id,))
        conn.commit()
