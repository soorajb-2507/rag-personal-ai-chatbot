import logging
from pathlib import Path
from typing import Optional
import pptx

logger = logging.getLogger(__name__)


def load_pptx(file_path: Path) -> list[dict]:
    """
    Extract text and slide numbers from a PowerPoint presentation.
    Returns: list of dicts: [{"text": str, "page_number": int, "section": str}]
    """
    try:
        prs = pptx.Presentation(str(file_path))
        extracted_slides = []

        for slide_idx, slide in enumerate(prs.slides, start=1):
            slide_texts = []
            slide_title = f"Slide {slide_idx}"

            for shape in slide.shapes:
                if shape.has_text_frame:
                    for paragraph in shape.text_frame.paragraphs:
                        p_text = paragraph.text.strip()
                        if p_text:
                            slide_texts.append(p_text)
                elif shape.has_table:
                    for row in shape.table.rows:
                        row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                        if row_text:
                            slide_texts.append(row_text)

            if slide_texts:
                # Use first line as potential title if available
                first_line = slide_texts[0]
                if len(first_line) < 60:
                    slide_title = f"Slide {slide_idx}: {first_line}"

                extracted_slides.append({
                    "text": "\n".join(slide_texts),
                    "page_number": slide_idx,
                    "section": slide_title
                })

        return extracted_slides
    except Exception as e:
        logger.error(f"Error loading PPTX {file_path}: {e}", exc_info=True)
        raise
