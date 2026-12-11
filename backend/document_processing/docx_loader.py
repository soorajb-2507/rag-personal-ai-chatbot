import logging
from pathlib import Path
from typing import Optional
import docx

logger = logging.getLogger(__name__)


def load_docx(file_path: Path) -> list[dict]:
    """
    Extract structured paragraphs, headings, and tables from a DOCX file.
    Returns: list of dicts: [{"text": str, "page_number": Optional[int], "section": Optional[str]}]
    """
    try:
        doc = docx.Document(str(file_path))
        sections = []
        current_heading = "General"
        current_paragraphs = []

        for p in doc.paragraphs:
            text = p.text.strip()
            if not text:
                continue

            # Detect heading styles
            if p.style and p.style.name and p.style.name.startswith("Heading"):
                if current_paragraphs:
                    sections.append({
                        "text": "\n\n".join(current_paragraphs),
                        "page_number": None,
                        "section": current_heading
                    })
                    current_paragraphs = []
                current_heading = text
            else:
                current_paragraphs.append(text)

        # Append remaining paragraphs
        if current_paragraphs:
            sections.append({
                "text": "\n\n".join(current_paragraphs),
                "page_number": None,
                "section": current_heading
            })

        # Process tables if present
        for t_idx, table in enumerate(doc.tables, start=1):
            table_rows = []
            for row in table.rows:
                row_cells = [cell.text.strip() for cell in row.cells]
                table_rows.append(" | ".join(row_cells))
            if table_rows:
                table_text = "\n".join(table_rows)
                sections.append({
                    "text": f"Table {t_idx}:\n{table_text}",
                    "page_number": None,
                    "section": f"Table {t_idx} (Section: {current_heading})"
                })

        return sections
    except Exception as e:
        logger.error(f"Error loading DOCX {file_path}: {e}", exc_info=True)
        raise
