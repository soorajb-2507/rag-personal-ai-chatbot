import logging
from pathlib import Path

logger = logging.getLogger(__name__)


def load_txt(file_path: Path) -> list[dict]:
    """
    Read plain text files with automatic encoding fallbacks.
    Returns: list of dicts: [{"text": str, "page_number": None, "section": "Document Content"}]
    """
    encodings = ["utf-8", "utf-8-sig", "latin-1", "cp1252", "iso-8859-1"]
    content = None

    for enc in encodings:
        try:
            with open(file_path, "r", encoding=enc) as f:
                content = f.read()
            break
        except (UnicodeDecodeError, LookupError):
            continue

    if content is None:
        raise ValueError(f"Could not decode text file {file_path.name} with standard encodings.")

    cleaned_content = content.strip()
    if not cleaned_content:
        return []

    return [{
        "text": cleaned_content,
        "page_number": None,
        "section": "Text Document"
    }]
