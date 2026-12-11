import re
import time
import json
import logging
from typing import AsyncGenerator, Optional
import httpx
from fastapi.concurrency import run_in_threadpool

from ..config import settings
from .query_processor import get_query_processor
from ..models.schemas import SourceCitation

logger = logging.getLogger(__name__)


class RAGPipeline:
    """
    End-to-end RAG Pipeline orchestrating retrieval, Ollama interaction,
    streaming SSE response delivery, and zero-crash offline fallbacks.
    """

    def __init__(self):
        self.processor = get_query_processor()

    async def check_ollama_status(self) -> dict:
        """Check if Ollama server is reachable and get list of available models."""
        base_url = settings.OLLAMA_BASE_URL.rstrip("/")
        try:
            async with httpx.AsyncClient(timeout=3.0) as client:
                resp = await client.get(f"{base_url}/api/tags")
                if resp.status_code == 200:
                    data = resp.json()
                    models = [m["name"] for m in data.get("models", [])]
                    configured = settings.OLLAMA_MODEL.strip()
                    model_available = any(
                        m == configured or (":" not in configured and m == f"{configured}:latest")
                        for m in models
                    )
                    return {
                        "connected": True,
                        "base_url": base_url,
                        "configured_model": settings.OLLAMA_MODEL,
                        "available_models": models,
                        "model_available": model_available
                    }
        except Exception as e:
            logger.warning(f"Ollama health check failed: {e}")

        return {
            "connected": False,
            "base_url": base_url,
            "configured_model": settings.OLLAMA_MODEL,
            "available_models": [],
            "model_available": False
        }

    async def generate_response_sync(
        self,
        query: str,
        conversation_history: Optional[list[dict]] = None,
        top_k: Optional[int] = None,
        threshold: Optional[float] = None,
        use_rag: bool = True,
        precomputed_processed: Optional[dict] = None
    ) -> dict:
        """
        Execute RAG generation synchronously.
        Returns: {content: str, sources: list[SourceCitation], duration_seconds: float, ollama_connected: bool, ...}
        """
        start_time = time.time()

        # 1. Process query and retrieve context in worker thread (unless already precomputed)
        if precomputed_processed is not None:
            processed = precomputed_processed
        else:
            processed = await run_in_threadpool(
                self.processor.process_query,
                query=query,
                conversation_history=conversation_history,
                top_k=top_k,
                threshold=threshold,
                use_rag=use_rag
            )

        citations = processed["citations"]
        messages_payload = processed["messages_payload"]
        retrieved_items = processed["retrieved_items"]

        # 2. Check Ollama connectivity & model availability
        ollama_status = await self.check_ollama_status()

        if not ollama_status["connected"] or not ollama_status["model_available"]:
            # Zero-crash graceful fallback with extractive context
            answer = self._generate_extractive_fallback(query, retrieved_items, ollama_status)
            duration = round(time.time() - start_time, 3)
            return {
                "content": answer,
                "sources": citations,
                "duration_seconds": duration,
                "ollama_model": settings.OLLAMA_MODEL,
                "ollama_connected": ollama_status["connected"],
                "used_rag": use_rag,
                "context_chunks_count": len(retrieved_items)
            }

        # 3. Call Ollama API
        base_url = settings.OLLAMA_BASE_URL.rstrip("/")
        try:
            async with httpx.AsyncClient(timeout=settings.OLLAMA_REQUEST_TIMEOUT) as client:
                payload = {
                    "model": settings.OLLAMA_MODEL,
                    "messages": messages_payload,
                    "stream": False,
                    "options": {
                        "temperature": 0.2,
                        "top_p": 0.9
                    }
                }
                resp = await client.post(f"{base_url}/api/chat", json=payload)
                if resp.status_code == 200:
                    data = resp.json()
                    content = data.get("message", {}).get("content", "")
                else:
                    logger.warning(f"Ollama returned HTTP {resp.status_code}: {resp.text}")
                    content = self._generate_extractive_fallback(query, retrieved_items, ollama_status)
        except Exception as e:
            logger.error(f"Error communicating with Ollama: {e}", exc_info=True)
            content = self._generate_extractive_fallback(query, retrieved_items, ollama_status)

        duration = round(time.time() - start_time, 3)
        return {
            "content": content,
            "sources": citations,
            "duration_seconds": duration,
            "ollama_model": settings.OLLAMA_MODEL,
            "ollama_connected": ollama_status["connected"],
            "used_rag": use_rag,
            "context_chunks_count": len(retrieved_items)
        }

    async def stream_response(
        self,
        query: str,
        conversation_history: Optional[list[dict]] = None,
        top_k: Optional[int] = None,
        threshold: Optional[float] = None,
        use_rag: bool = True
    ) -> AsyncGenerator[str, None]:
        """
        Stream SSE chunks for the RAG response.
        Emits metadata first (sources, info), then tokens, then final done event.
        """
        start_time = time.time()

        # 1. Process query and retrieve context in worker thread
        processed = await run_in_threadpool(
            self.processor.process_query,
            query=query,
            conversation_history=conversation_history,
            top_k=top_k,
            threshold=threshold,
            use_rag=use_rag
        )

        citations = processed["citations"]
        messages_payload = processed["messages_payload"]
        retrieved_items = processed["retrieved_items"]

        # Initial event: Sources and metadata
        citations_data = [c.dict() for c in citations]
        init_event = {
            "event": "meta",
            "sources": citations_data,
            "chunks_count": len(retrieved_items),
            "used_rag": use_rag
        }
        yield f"data: {json.dumps(init_event)}\n\n"

        # 2. Check Ollama connectivity & model availability
        ollama_status = await self.check_ollama_status()
        base_url = settings.OLLAMA_BASE_URL.rstrip("/")

        if not ollama_status["connected"] or not ollama_status["model_available"]:
            # Stream extractive fallback tokens progressively preserving exact markdown formatting
            fallback_text = self._generate_extractive_fallback(query, retrieved_items, ollama_status)
            for chunk in re.findall(r"\S+\s*|\n+", fallback_text):
                token_event = {"event": "token", "token": chunk}
                yield f"data: {json.dumps(token_event)}\n\n"
                await asyncio_sleep(0.01)

            done_event = {
                "event": "done",
                "duration_seconds": round(time.time() - start_time, 3),
                "ollama_connected": ollama_status["connected"]
            }
            yield f"data: {json.dumps(done_event)}\n\n"
            return

        # 3. Stream from Ollama
        try:
            async with httpx.AsyncClient(timeout=settings.OLLAMA_REQUEST_TIMEOUT) as client:
                payload = {
                    "model": settings.OLLAMA_MODEL,
                    "messages": messages_payload,
                    "stream": True,
                    "options": {
                        "temperature": 0.2,
                        "top_p": 0.9
                    }
                }
                async with client.stream("POST", f"{base_url}/api/chat", json=payload) as resp:
                    if resp.status_code == 200:
                        async for line in resp.aiter_lines():
                            if not line or not line.strip():
                                continue
                            try:
                                chunk_data = json.loads(line)
                                token = chunk_data.get("message", {}).get("content", "")
                                if token:
                                    token_event = {"event": "token", "token": token}
                                    yield f"data: {json.dumps(token_event)}\n\n"
                                if chunk_data.get("done"):
                                    break
                            except json.JSONDecodeError:
                                continue
                    else:
                        error_msg = f"\n\n*(Ollama returned status {resp.status_code}. Using extractive fallback)*\n\n"
                        yield f"data: {json.dumps({'event': 'token', 'token': error_msg})}\n\n"
                        fallback_text = self._generate_extractive_fallback(query, retrieved_items, ollama_status)
                        yield f"data: {json.dumps({'event': 'token', 'token': fallback_text})}\n\n"
        except Exception as e:
            logger.error(f"Ollama streaming exception: {e}", exc_info=True)
            fallback_text = self._generate_extractive_fallback(query, retrieved_items, ollama_status)
            yield f"data: {json.dumps({'event': 'token', 'token': fallback_text})}\n\n"

        done_event = {
            "event": "done",
            "duration_seconds": round(time.time() - start_time, 3),
            "ollama_connected": True
        }
        yield f"data: {json.dumps(done_event)}\n\n"

    def _format_excerpt_blockquote(self, text: str) -> str:
        """Format retrieved text safely inside a Markdown blockquote without oversized headings."""
        formatted_lines = []
        for line in text.splitlines():
            stripped = line.strip()
            heading_match = re.match(r"^(#{1,6})\s+(.+)$", stripped)
            if heading_match:
                formatted_lines.append(f"> **{heading_match.group(2).strip()}**")
            elif stripped:
                formatted_lines.append(f"> {stripped}")
            else:
                formatted_lines.append(">")
        return "\n".join(formatted_lines)

    def _generate_extractive_fallback(self, query: str, retrieved_items: list[tuple[dict, float]], ollama_status: dict) -> str:
        """
        Generate a helpful extractive response when Ollama is offline or unavailable.
        Ensures the application never crashes and still presents retrieved document evidence.
        """
        header = ""
        if not ollama_status.get("connected"):
            header = "> ⚠️ **Local LLM Notice**: Ollama is not currently running or reachable at `" + settings.OLLAMA_BASE_URL + "`.\n> To enable generative answers, start Ollama (`ollama serve`) and pull your model (`ollama pull " + settings.OLLAMA_MODEL + "`).\n\n"
        elif not ollama_status.get("model_available"):
            header = "> ⚠️ **Local LLM Notice**: Ollama is running, but model `" + settings.OLLAMA_MODEL + "` is not installed locally.\n> Run `ollama pull " + settings.OLLAMA_MODEL + "` in your terminal (or switch models in Settings) to enable full generative answers.\n\n"

        if not retrieved_items:
            return header + "I couldn't find enough information in your uploaded documents to answer this confidently."

        top_chunk, top_score = retrieved_items[0]
        doc_name = top_chunk.get("document_name", "Document")
        page = top_chunk.get("page_number")
        section = top_chunk.get("section", "General")
        text = top_chunk.get("chunk_text", "").strip()

        loc_str = f"**{doc_name}**"
        if page:
            loc_str += f" (Page {page})"
        elif section:
            loc_str += f" ({section})"

        response_lines = [
            header + f"Based on your uploaded documents, here is the most relevant information retrieved for **'{query}'**:\n",
            f"### Key Excerpt from {loc_str}:",
            self._format_excerpt_blockquote(text) + "\n"
        ]

        if len(retrieved_items) > 1:
            response_lines.append("### Additional Relevant Context:")
            for c, s in retrieved_items[1:3]:
                dname = c.get("document_name", "Document")
                p = c.get("page_number")
                sec = c.get("section", "")
                snippet = c.get("chunk_text", "")[:200].strip() + "..."
                quoted_snippet = self._format_excerpt_blockquote(snippet).replace("\n", "\n  ")
                ref = f"- **{dname}**" + (f" (Page {p})" if p else f" ({sec})" if sec else "") + f" *(Similarity: {s:.2f})*:\n  {quoted_snippet}"
                response_lines.append(ref)

        return "\n".join(response_lines)


import asyncio
async def asyncio_sleep(delay: float):
    await asyncio.sleep(delay)


_pipeline_instance: Optional[RAGPipeline] = None


def get_rag_pipeline() -> RAGPipeline:
    global _pipeline_instance
    if _pipeline_instance is None:
        _pipeline_instance = RAGPipeline()
    return _pipeline_instance
