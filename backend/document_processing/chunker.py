import re
import uuid
from typing import Optional
from ..config import settings


class IntelligentChunker:
    """
    Intelligent Semantic Chunker that preserves paragraphs, headings,
    and sections while maintaining configurable word/token size and overlap.
    """

    def __init__(self, chunk_size: Optional[int] = None, chunk_overlap: Optional[int] = None):
        self.chunk_size = chunk_size or settings.CHUNK_SIZE
        self.chunk_overlap = chunk_overlap or settings.CHUNK_OVERLAP

    def chunk_document_sections(
        self,
        doc_id: str,
        doc_name: str,
        file_type: str,
        sections: list[dict]
    ) -> list[dict]:
        """
        Process a list of extracted raw sections into optimized chunks.
        Each input section is a dict: {"text": str, "page_number": Optional[int], "section": Optional[str]}
        Returns: list of structured chunk dicts.
        """
        chunks = []
        chunk_index = 0

        for sec in sections:
            raw_text = sec.get("text", "").strip()
            if not raw_text:
                continue

            page_number = sec.get("page_number")
            section_title = sec.get("section") or "General"

            # Split raw text into natural semantic units (paragraphs, headings)
            paragraphs = self._split_into_paragraphs(raw_text)

            current_chunk_parts: list[str] = []
            current_word_count = 0
            current_section = section_title

            def emit_chunk(text_val: str, word_cnt: int):
                nonlocal chunk_index
                chunk_id = f"{doc_id}_{chunk_index}"
                chunks.append({
                    "id": chunk_id,
                    "document_id": doc_id,
                    "document_name": doc_name,
                    "chunk_index": chunk_index,
                    "chunk_text": text_val,
                    "page_number": page_number,
                    "section": current_section,
                    "file_type": file_type,
                    "word_count": word_cnt
                })
                chunk_index += 1

            for para in paragraphs:
                para_words = para.split()
                if not para_words:
                    continue

                # If single paragraph is larger than chunk_size, split with sliding window
                if len(para_words) > self.chunk_size:
                    # Flush any accumulated paragraphs first
                    if current_chunk_parts:
                        joined_text = "\n\n".join(current_chunk_parts)
                        all_words = joined_text.split()
                        emit_chunk(joined_text, len(all_words))
                        overlap_words = all_words[-self.chunk_overlap:] if self.chunk_overlap > 0 else []
                        current_chunk_parts = [" ".join(overlap_words)] if overlap_words else []
                        current_word_count = len(overlap_words)

                    # Slide through the large paragraph
                    large_para_chunks = self._sliding_window_words(
                        para_words,
                        self.chunk_size,
                        self.chunk_overlap
                    )
                    for l_words in large_para_chunks:
                        emit_chunk(" ".join(l_words), len(l_words))
                        overlap_words = l_words[-self.chunk_overlap:] if self.chunk_overlap > 0 else []
                        current_chunk_parts = [" ".join(overlap_words)] if overlap_words else []
                        current_word_count = len(overlap_words)
                    continue

                # If adding this paragraph exceeds chunk_size, emit current chunk
                if current_word_count + len(para_words) > self.chunk_size:
                    if current_chunk_parts:
                        joined_text = "\n\n".join(current_chunk_parts)
                        all_words = joined_text.split()
                        emit_chunk(joined_text, len(all_words))
                        overlap_words = all_words[-self.chunk_overlap:] if self.chunk_overlap > 0 else []
                        current_chunk_parts = ([" ".join(overlap_words)] if overlap_words else []) + [para]
                        current_word_count = len(overlap_words) + len(para_words)
                    else:
                        current_chunk_parts = [para]
                        current_word_count = len(para_words)
                else:
                    current_chunk_parts.append(para)
                    current_word_count += len(para_words)

            # Flush remaining paragraphs in the section
            if current_chunk_parts:
                joined_text = "\n\n".join(current_chunk_parts)
                emit_chunk(joined_text, len(joined_text.split()))

        return chunks

    def _split_into_paragraphs(self, text: str) -> list[str]:
        """Split text by double linebreaks, bullet points, or numbering."""
        # Normalize carriage returns
        cleaned = text.replace("\r\n", "\n").replace("\r", "\n")
        # Split on two or more newlines
        parts = re.split(r"\n\s*\n+", cleaned)
        paragraphs = []
        for p in parts:
            p_strip = p.strip()
            if p_strip:
                paragraphs.append(p_strip)
        return paragraphs

    def _sliding_window_words(self, words: list[str], size: int, overlap: int) -> list[list[str]]:
        """Slice list of words into overlapping windows."""
        result = []
        step = max(1, size - overlap)
        for i in range(0, len(words), step):
            window = words[i:i + size]
            if window:
                result.append(window)
            if i + size >= len(words):
                break
        return result
