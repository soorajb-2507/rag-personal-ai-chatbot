import logging
from pathlib import Path
import pandas as pd

logger = logging.getLogger(__name__)


def load_xlsx(file_path: Path) -> list[dict]:
    """
    Extract structured sheet text and tables from Excel (.xlsx) files.
    Returns: list of dicts: [{"text": str, "page_number": int, "section": str}]
    """
    try:
        excel_file = pd.ExcelFile(str(file_path))
        extracted_sheets = []

        for sheet_idx, sheet_name in enumerate(excel_file.sheet_names, start=1):
            df = pd.read_excel(excel_file, sheet_name=sheet_name)
            if df.empty:
                continue

            # Convert non-empty dataframe to markdown-style formatted text
            df_clean = df.dropna(how="all")
            # Format row by row with header descriptions
            headers = [str(c) for c in df_clean.columns]
            rows_text = [f"Columns: {', '.join(headers)}"]

            for r_idx, row in df_clean.head(500).iterrows():  # Cap large sheets to 500 rows per sheet
                row_items = [f"{col}: {val}" for col, val in zip(headers, row.values) if pd.notna(val)]
                if row_items:
                    rows_text.append(f"Row {r_idx + 1}: " + "; ".join(row_items))

            sheet_text = f"Sheet: {sheet_name}\n" + "\n".join(rows_text)
            extracted_sheets.append({
                "text": sheet_text,
                "page_number": sheet_idx,
                "section": f"Sheet '{sheet_name}'"
            })

        return extracted_sheets
    except Exception as e:
        logger.error(f"Error loading XLSX {file_path}: {e}", exc_info=True)
        raise
