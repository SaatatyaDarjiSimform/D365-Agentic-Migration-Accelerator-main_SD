"""Type inference utilities for CSV column data."""

import re
from typing import Any

DATE_PATTERNS = [
    (re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}"), "datetime"),
    (re.compile(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}"), "datetime"),
    (re.compile(r"^\d{2}/\d{2}/\d{4} \d{2}:\d{2}:\d{2}"), "datetime"),
    (re.compile(r"^\d{4}-\d{2}-\d{2}$"), "date"),
    (re.compile(r"^\d{2}/\d{2}/\d{4}$"), "date"),
    (re.compile(r"^\d{2}-\d{2}-\d{4}$"), "date"),
    (re.compile(r"^\d{2}\.\d{2}\.\d{4}$"), "date"),
]


def _is_integer(value: str) -> bool:
    try:
        int(str(value).replace(",", "").replace(" ", ""))
        return "." not in str(value)
    except (ValueError, AttributeError):
        return False


def _is_float(value: str) -> bool:
    try:
        float(str(value).replace(",", "").replace(" ", ""))
        return True
    except (ValueError, AttributeError):
        return False


def _is_boolean(value: str) -> bool:
    return str(value).strip().lower() in {
        "true", "false", "yes", "no", "y", "n", "1", "0", "t", "f",
    }


def _infer_single_value(value: Any) -> str:
    if value is None or (isinstance(value, str) and value.strip() == ""):
        return "null"
    s = str(value).strip()
    if _is_boolean(s):
        return "boolean"
    if _is_integer(s):
        return "integer"
    if _is_float(s):
        return "float"
    for pattern, dtype in DATE_PATTERNS:
        if pattern.match(s):
            return dtype
    return "string"


def infer_column_type(sample_values: list[Any]) -> str:
    """Infer the type of a column from sample values. Majority vote strategy."""
    if not sample_values:
        return "string"
    non_null = [v for v in sample_values if v is not None and str(v).strip() != ""]
    if not non_null:
        return "string"
    type_counts: dict[str, int] = {}
    for val in non_null:
        inferred = _infer_single_value(val)
        type_counts[inferred] = type_counts.get(inferred, 0) + 1
    type_counts.pop("null", None)
    if not type_counts:
        return "string"
    # Promote int+float → float
    if "integer" in type_counts and "float" in type_counts:
        type_counts["float"] = type_counts.get("float", 0) + type_counts.pop("integer", 0)
    # Promote date+datetime → datetime
    if "date" in type_counts and "datetime" in type_counts:
        type_counts["datetime"] = type_counts.get("datetime", 0) + type_counts.pop("date", 0)
    return max(type_counts, key=type_counts.get)


def infer_all_columns(sample_df) -> dict[str, str]:
    return {col: infer_column_type(sample_df[col].dropna().head(50).tolist()) for col in sample_df.columns}