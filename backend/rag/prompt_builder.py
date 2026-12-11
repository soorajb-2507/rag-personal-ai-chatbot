from typing import Optional
from ..config import settings
from ..models.schemas import SourceCitation

SYSTEM_PROMPT_TEMPLATE = """You are a personal knowledge assistant. Answer the user's question using the retrieved context whenever possible. Do not invent facts that are not supported by the retrieved information. If the answer cannot be found in the uploaded documents, clearly state that the information was not found in the available knowledge base.

Guidelines:
1. Ground your answers directly in the retrieved context provided below.
2. If the retrieved context does not contain enough information to answer the question, state: "I couldn't find enough information in your uploaded documents to answer this confidently."
3. Do not make up citations, document titles, or facts not present in the context.
4. When relevant, mention the document name or section you found the information in.
5. Provide clear, structured, concise, and helpful answers using markdown formatting."""


def format_context_chunks(retrieved_items: list[tuple[dict, float]]) -> tuple[str, list[SourceCitation]]:
    """
    Format retrieved chunks into a clean context string for the LLM prompt,
    and generate structured source citations.
    """
    if not retrieved_items:
        return "No relevant documents found in knowledge base.", []

    context_blocks = []
    citations = []

    for idx, (chunk, score) in enumerate(retrieved_items, start=1):
        doc_name = chunk.get("document_name") or "Unknown Document"
        page = chunk.get("page_number")
        section = chunk.get("section")
        file_type = chunk.get("file_type") or "file"
        chunk_text = chunk.get("chunk_text", "").strip()

        # Build header line
        header_parts = [f"Source [{idx}]", f"Document: {doc_name}"]
        if page:
            header_parts.append(f"Page: {page}")
        if section:
            header_parts.append(f"Section: {section}")
        header_parts.append(f"Similarity Score: {score:.2f}")
        header_str = " | ".join(header_parts)

        context_blocks.append(f"--- {header_str} ---\n{chunk_text}\n")

        # Create snippet (first 180 chars)
        snippet = chunk_text[:180] + ("..." if len(chunk_text) > 180 else "")

        citations.append(SourceCitation(
            chunk_id=chunk.get("id", str(idx)),
            document_id=chunk.get("document_id", ""),
            document_name=doc_name,
            file_type=file_type,
            page_number=page,
            section=section,
            similarity_score=score,
            snippet=snippet
        ))

    context_str = "\n".join(context_blocks)
    return context_str, citations


def build_rag_prompt(
    user_query: str,
    context_str: str,
    conversation_history: Optional[list[dict]] = None,
    max_history: Optional[int] = None
) -> tuple[str, list[dict]]:
    """
    Construct the final prompt and messages payload for the Ollama chat endpoint.
    Returns: (system_prompt, messages_list)
    """
    limit = max_history or settings.MAX_HISTORY_MESSAGES
    messages = []

    # System instruction
    messages.append({
        "role": "system",
        "content": SYSTEM_PROMPT_TEMPLATE
    })

    # Add historical messages (excluding the current one)
    if conversation_history:
        recent_history = conversation_history[-limit:]
        for msg in recent_history:
            role = msg.get("role")
            content = msg.get("content", "")
            if role in ["user", "assistant"] and content:
                messages.append({
                    "role": role,
                    "content": content
                })

    # Current user message augmented with retrieved context
    augmented_user_message = f"""--- RETRIEVED KNOWLEDGE BASE CONTEXT ---
{context_str}
--- END RETRIEVED CONTEXT ---

User Question: {user_query}

Please answer the question based strictly on the retrieved context above."""

    messages.append({
        "role": "user",
        "content": augmented_user_message
    })

    return SYSTEM_PROMPT_TEMPLATE, messages
