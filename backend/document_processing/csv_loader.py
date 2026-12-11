import logging
from pathlib import Path
import pandas as pd

logger = logging.getLogger(__name__)


def load_csv(file_path: Path) -> list[dict]:
    """
    Extract structured tabular text from a CSV file.
    Returns: list of dicts: [{"text": str, "page_number": None, "section": str}]
    """
    try:
        # Try reading with utf-8 first, fallback to latin-1
        try:
            df = pd.read_csv(str(file_path), encoding="utf-8")
        except UnicodeDecodeError:
            df = pd.read_csv(str(file_path), encoding="latin-1")

        if df.empty:
            return []

        df_clean = df.dropna(how="all")
        headers = [str(c) for c in df_clean.columns]
        header_summary = f"CSV Dataset: {file_path.name}\nColumns: {', '.join(headers)}"

        # Group rows into batches to create cohesive chunks
        batch_size = 25
        extracted_sections = []
        total_rows = len(df_clean)

        for start_idx in range(0, total_rows, batch_size):
            batch_df = df_clean.iloc[start_idx:start_idx + batch_size]
            batch_lines = [header_summary]

            for r_idx, row in batch_df.iterrows():
                row_items = [f"{col}: {val}" for col, val in zip(headers, row.values) if pd.notna(val)]
                if row_items:
                    batch_lines.append(f"Row {r_idx + 1}: " + "; ".join(row_items))

            section_text = "\n".join(batch_lines)
            extracted_sections.append({
                "text": section_text,
                "page_number": None,
                "section": f"Rows {start_idx + 1}-{min(start_idx + batch_size, total_rows)}"
            })

        return extracted_sections
    except Exception as e:
        logger.error(f"Error loading CSV {file_path}: {e}", exc_info=True)
        raise
