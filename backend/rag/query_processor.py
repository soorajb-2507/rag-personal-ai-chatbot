import re
import logging
from typing import Optional
import numpy as np

from .retriever import get_retriever
from .prompt_builder import format_context_chunks, build_rag_prompt
from ..models.schemas import SourceCitation

logger = logging.getLogger(__name__)


class QueryProcessor:
    """
    Modular processor for query normalization, retrieval execution,
    context formatting, and prompt synthesis.
    """

    def __init__(self):
        self.retriever = get_retriever()

    def clean_query(self, query: str) -> str:
        """Sanitize and normalize query string."""
        if not query:
            return ""
        cleaned = re.sub(r"\s+", " ", query.strip())
        return cleaned

    def process_query(
        self,
        query: str,
        conversation_history: Optional[list[dict]] = None,
        top_k: Optional[int] = None,
        threshold: Optional[float] = None,
        use_rag: bool = True
    ) -> dict:
        """
        Process a user question through the complete RAG preparation workflow.
        Returns a dict containing all artifacts ready for LLM generation or debugging.
        """
        cleaned_query = self.clean_query(query)

        if use_rag:
            # 1. Semantic Retrieval
            retrieved_items, query_embedding = self.retriever.retrieve(
                query=cleaned_query,
                top_k=top_k,
                threshold=threshold
            )
            # 2. Context Construction & Citations
            context_str, citations = format_context_chunks(retrieved_items)
        else:
            retrieved_items = []
            query_embedding = np.array([])
            context_str = "RAG is disabled for this request."
            citations = []

        # 3. Prompt Construction
        system_prompt, messages_payload = build_rag_prompt(
            user_query=cleaned_query,
            context_str=context_str,
            conversation_history=conversation_history
        )

        return {
            "query": cleaned_query,
            "query_embedding": query_embedding,
            "retrieved_items": retrieved_items,
            "context_str": context_str,
            "citations": citations,
            "system_prompt": system_prompt,
            "messages_payload": messages_payload
        }


_processor_instance: Optional[QueryProcessor] = None


def get_query_processor() -> QueryProcessor:
    global _processor_instance
    if _processor_instance is None:
        _processor_instance = QueryProcessor()
    return _processor_instance
