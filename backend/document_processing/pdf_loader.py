import logging
from pathlib import Path
from typing import Optional
import pypdf

logger = logging.getLogger(__name__)


def load_pdf(file_path: Path) -> list[dict]:
    """
    Extract text and page metadata from a PDF file.
    Returns: list of dicts: [{"text": str, "page_number": int, "section": Optional[str]}]
    """
    extracted_pages = []
    try:
        reader = pypdf.PdfReader(str(file_path))
        if reader.is_encrypted:
            try:
                reader.decrypt("")
            except Exception as decrypt_err:
                logger.warning(f"Encrypted PDF could not be decrypted: {decrypt_err}")
                raise ValueError("PDF is password-protected and cannot be read.")

        total_pages = len(reader.pages)
        for page_idx, page in enumerate(reader.pages):
            page_num = page_idx + 1
            try:
                text = page.extract_text() or ""
                cleaned_text = " ".join(text.split())
                if cleaned_text:
                    extracted_pages.append({
                        "text": cleaned_text,
                        "page_number": page_num,
                        "section": f"Page {page_num} of {total_pages}"
                    })
            except Exception as page_err:
                logger.warning(f"Failed to extract text from page {page_num} in {file_path.name}: {page_err}")

        if not extracted_pages:
            logger.warning(f"No extractable text found in PDF: {file_path.name}")

        return extracted_pages
    except Exception as e:
        logger.error(f"Error loading PDF {file_path}: {e}", exc_info=True)
        raise
