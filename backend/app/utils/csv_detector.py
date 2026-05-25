"""
Peeks at the first row of a CSV and decides which adapter to use.
Called at upload time — cheap, reads header only.

IMPROVEMENT: Detects D365 HEAD-row pattern for proper header handling.
"""

import csv
import chardet
from pathlib import Path
from typing import Optional

DISCRIMINATOR_CANDIDATES = [
    "table_name", "entity_type", "object_type", "module",
    "__table__", "record_type", "sheet_name", "entity",
]


def detect_encoding(fp: Path) -> str:
    try:
        with open(fp, "rb") as f:
            result = chardet.detect(f.read(10000))
        enc = result.get("encoding", "utf-8")
        return enc if result.get("confidence", 0) >= 0.7 else "utf-8"
    except Exception:
        return "utf-8"


def detect_csv_type(fp: Path) -> dict:
    """
    Returns:
        {
            "adapter_type"       : "csv" | "csv_multi",
            "discriminator_column": str | None,
            "is_d365"            : bool,
            "d365_entity_name"   : str | None,
            "has_row_index_col"  : bool,
        }
    """
    encoding = detect_encoding(fp)
    try:
        with open(fp, "r", encoding=encoding, errors="replace") as f:
            sample = f.read(8192)
        dialect = csv.Sniffer().sniff(sample, delimiters=",\t;|")
        delimiter = dialect.delimiter
    except Exception:
        delimiter = ","

    # Read first few rows to detect D365 pattern and discriminator
    rows = []
    try:
        with open(fp, "r", encoding=encoding, errors="replace") as f:
            reader = csv.reader(f, delimiter=delimiter)
            for i, row in enumerate(reader):
                if i >= 5:
                    break
                rows.append(row)
    except Exception:
        return {
            "adapter_type": "csv",
            "discriminator_column": None,
            "is_d365": False,
            "d365_entity_name": None,
            "has_row_index_col": False,
        }

    # ── D365 HEAD-row detection ──
    is_d365 = False
    d365_entity_name = None
    has_row_index_col = False
    header_row_idx = 0

    if rows:
        from app.utils.header_detector import is_d365_head_row, extract_d365_meta

        first_row = [v.strip() for v in rows[0]] if rows[0] else []
        if is_d365_head_row(first_row):
            is_d365 = True
            name, _ = extract_d365_meta(first_row)
            d365_entity_name = name
            header_row_idx = 1  # Headers are in the row after HEAD

            # Check for row-index column
            if len(rows) >= 2 and rows[1]:
                has_row_index_col = str(rows[1][0]).strip() == "0"

    # ── Read actual headers ──
    headers = []
    if header_row_idx < len(rows):
        headers = [h.strip().lower() for h in rows[header_row_idx]]
    elif rows:
        headers = [h.strip().lower() for h in rows[0]]

    # ── Check discriminator ──
    for candidate in DISCRIMINATOR_CANDIDATES:
        if candidate in headers:
            # Find original-case column name
            idx = headers.index(candidate)
            raw_headers = rows[header_row_idx] if header_row_idx < len(rows) else rows[0]
            original = raw_headers[idx].strip() if idx < len(raw_headers) else candidate
            return {
                "adapter_type": "csv_multi",
                "discriminator_column": original,
                "is_d365": is_d365,
                "d365_entity_name": d365_entity_name,
                "has_row_index_col": has_row_index_col,
            }

    return {
        "adapter_type": "csv",
        "discriminator_column": None,
        "is_d365": is_d365,
        "d365_entity_name": d365_entity_name,
        "has_row_index_col": has_row_index_col,
    }