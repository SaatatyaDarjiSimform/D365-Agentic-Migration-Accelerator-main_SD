"""
Robust header row detection for CSV and Excel files.

Handles D365 F&O / Business Central export format where a metadata row
precedes the actual column headers:

    HEAD | MULTIPLE | Payment Terms | 3        ← metadata row (table ID, NOT row count)
    0 | Code | Due Date Calculation | ...      ← header row (first col is row index)
    1 | 10 DAYS | 10D | ...                   ← data rows

Also handles generic files where headers may appear at any row,
and files with title/header rows before the actual column headers.
"""

import logging
import re
from typing import Optional, Tuple

import pandas as pd

logger = logging.getLogger(__name__)

MAX_HEADER_SCAN_ROWS = 20

# D365 HEAD row type markers
_D365_TYPE_MARKERS = {"ITEMS", "MULTIPLE", "HEAD", "HEADER", "EXPORT", "DATA"}


def is_d365_head_row(values: list) -> bool:
    """
    Check if a row is a D365 F&O / BC metadata marker row.

    D365 pattern:  HEAD | <TYPE> | <EntityName> | <TableObjectID>
    Examples:
        HEAD | ITEMS    | Item          | 27
        HEAD | MULTIPLE | Payment Terms | 3
        HEAD | MULTIPLE | Customer      | 18

    Note: The 4th value is the D365 table object ID, NOT a row count.
    Table 27 = Item, Table 18 = Customer, Table 23 = Vendor, etc.
    """
    if not values or len(values) < 2:
        return False

    first = str(values[0]).strip().upper()
    if first != "HEAD":
        return False

    second = str(values[1]).strip().upper()
    if second in _D365_TYPE_MARKERS:
        return True

    # Fallback: HEAD | <word> | <word> | <integer>
    if len(values) >= 4:
        try:
            int(str(values[3]).strip())
            return True
        except (ValueError, TypeError):
            pass

    return False


def extract_d365_meta(head_row: list) -> Tuple[Optional[str], Optional[int]]:
    """
    Extract (entity_name, table_object_id) from a D365 HEAD row.

    HEAD | MULTIPLE | Payment Terms | 3  →  ("Payment Terms", 3)
    HEAD | ITEMS    | Item          | 27 →  ("Item", 27)

    The integer is the D365/BC table object ID (27=Item, 18=Customer, etc.),
    NOT the number of data rows.
    """
    name = None
    table_id = None
    if len(head_row) >= 3:
        n = str(head_row[2]).strip()
        if n and n.upper() not in _D365_TYPE_MARKERS:
            name = n
    if len(head_row) >= 4:
        try:
            table_id = int(str(head_row[3]).strip())
        except (ValueError, TypeError):
            pass
    return name, table_id


def _score_header_likelihood(values: list) -> float:
    """
    Score (0.0 – 1.0) how likely a row is a column header row.

    Real headers typically:
      - Contain mostly non-numeric strings with letters / underscores
      - Have few or no nulls
      - Don't look like GUIDs, ISO dates, or long digit strings
    """
    if not values:
        return 0.0

    non_null = [v for v in values if pd.notna(v) and str(v).strip()]
    if not non_null:
        return 0.0

    string_like = 0
    for v in non_null:
        s = str(v).strip()

        # Pure number → probably not a header name (except "0" in D365 row-index col)
        try:
            float(s)
            if s != "0":
                continue
        except ValueError:
            pass

        # Skip GUIDs  {D4A24F64-8D29-...}
        if re.match(r"^\{?[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-", s):
            continue

        # Skip ISO dates  2026-03-27T03:31:47.017Z
        if re.match(r"^\d{4}-\d{2}-\d{2}[T ]", s):
            continue

        # Must contain at least one letter or underscore
        if re.search(r"[A-Za-z_]", s):
            string_like += 1

    score = string_like / len(non_null)

    # Bonus for many non-null columns (headers usually span wider than metadata)
    if len(non_null) > 5:
        score = min(1.0, score + 0.1)
    if len(non_null) > 15:
        score = min(1.0, score + 0.1)

    return score


def _detect_row_index_column(
    df_raw: pd.DataFrame, header_row: int, d365_found: bool
) -> bool:
    """
    Detect whether the first column is a D365-style row index (0, 1, 2, 3…).

    In D365 exports the header row starts with "0" and data rows are
    sequentially numbered 1, 2, 3…
    """
    if header_row >= len(df_raw) or len(df_raw.columns) == 0:
        return False

    header_first = str(df_raw.iloc[header_row].iloc[0]).strip()

    # D365 pattern: header row's first value is "0"
    if header_first == "0" and d365_found:
        # Verify with data rows
        if header_row + 1 < len(df_raw):
            vals = []
            for r in range(header_row + 1, min(header_row + 6, len(df_raw))):
                try:
                    vals.append(int(float(df_raw.iloc[r].iloc[0])))
                except (ValueError, TypeError):
                    return False
            if vals and vals == list(range(vals[0], vals[0] + len(vals))):
                return True
        return True  # D365 + "0" is strong enough signal on its own

    # General pattern: first column has sequential integers in data rows
    # Only apply this to unlabeled/index-like headers. A real business key named
    # "id" can also be sequential and must be preserved.
    if header_first.lower() not in {"", "nan", "index", "row", "row_no", "row_number", "#"}:
        return False

    if header_row + 2 < len(df_raw):
        vals = []
        for r in range(header_row + 1, min(header_row + 6, len(df_raw))):
            try:
                vals.append(int(float(df_raw.iloc[r].iloc[0])))
            except (ValueError, TypeError):
                return False
        if len(vals) >= 3 and vals == list(range(vals[0], vals[0] + len(vals))):
            return True

    return False


def detect_header_in_rows(
    df_raw: pd.DataFrame,
    max_scan: int = MAX_HEADER_SCAN_ROWS,
) -> dict:
    """
    Scan raw DataFrame rows (read with ``header=None``) to detect:

      - D365 HEAD metadata row
      - Actual header row index
      - Entity name and table object ID from D365 metadata
      - Whether first column is a row index that should be dropped

    Returns
    -------
    dict with keys:
        header_row        : int               – 0-based row for pd.read_*(header=…)
        d365_head_row     : bool              – D365 HEAD row was found
        d365_entity_name  : str | None        – Entity name from HEAD row
        d365_table_id     : int | None        – D365 table object ID (informational)
        has_row_index_col : bool              – First column is a sequential index
    """
    result = {
        "header_row": 0,
        "d365_head_row": False,
        "d365_entity_name": None,
        "d365_table_id": None,
        "has_row_index_col": False,
    }

    if df_raw.empty:
        return result

    n_rows = min(max_scan, len(df_raw))
    best_header_row = 0
    best_score = -1.0
    d365_found = False

    for idx in range(n_rows):
        row_values = df_raw.iloc[idx].tolist()

        # ── D365 HEAD row ──
        if is_d365_head_row(row_values):
            result["d365_head_row"] = True
            name, table_id = extract_d365_meta(row_values)
            result["d365_entity_name"] = name
            result["d365_table_id"] = table_id
            d365_found = True
            logger.info(
                f"D365 HEAD row at row {idx}: entity={name}, table_id={table_id}"
            )
            # Header is always the NEXT row after HEAD
            if idx + 1 < n_rows:
                best_header_row = idx + 1
                best_score = 1.0  # Definitive match
            break

        # ── General header scoring ──
        score = _score_header_likelihood(row_values)
        if score > best_score:
            best_score = score
            best_header_row = idx

    result["header_row"] = best_header_row

    # ── Row index column detection ──
    result["has_row_index_col"] = _detect_row_index_column(
        df_raw, best_header_row, d365_found
    )

    logger.info(
        f"Header detection result: header_row={best_header_row}, "
        f"d365={d365_found}, row_index_col={result['has_row_index_col']}, "
        f"entity={result.get('d365_entity_name')}"
    )

    return result
