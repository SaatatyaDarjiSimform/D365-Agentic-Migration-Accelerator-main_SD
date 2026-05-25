"""Semantic type inference for source metadata."""

import re
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class SemanticResult:
    semantic_type: str
    confidence: float
    reason: str


SEMANTIC_PATTERNS: list[tuple[str, list[str], str]] = [
    ("Email", [r"e[_-]?mail", r"mail_addr"], "email-like column name"),
    ("Phone", [r"phone", r"mobile", r"telephone", r"contact_no"], "phone-like column name"),
    ("GSTIN", [r"gst", r"gstin"], "GST tax identifier column name"),
    ("PAN", [r"\bpan\b", r"pan_no", r"pan_number"], "PAN identifier column name"),
    ("Aadhaar", [r"aadhaar", r"aadhar", r"uid_number"], "Aadhaar identifier column name"),
    ("VendorAccount", [r"vend(or)?(_)?(id|no|num|account)", r"vendor_code"], "vendor account column name"),
    ("CustomerAccount", [r"cust(omer)?(_)?(id|no|num|account)", r"customer_code"], "customer account column name"),
    ("LedgerAccount", [r"ledger", r"gl_?account", r"main_?account"], "ledger account column name"),
    ("CurrencyAmount", [r"amount", r"amt", r"balance", r"debit", r"credit", r"price", r"cost"], "money-like column name"),
    ("CurrencyCode", [r"currency", r"currency_code", r"curr"], "currency code column name"),
    ("Date", [r"date", r"posted_on", r"created_at", r"updated_at"], "date-like column name"),
    ("BooleanFlag", [r"is_", r"has_", r"blocked", r"active", r"enabled", r"flag"], "flag-like column name"),
    ("Address", [r"address", r"street", r"city", r"state", r"postal", r"zip"], "address-like column name"),
    ("Name", [r"name", r"description", r"display_name"], "name/description column name"),
]

VALUE_PATTERNS: list[tuple[str, re.Pattern[str], str]] = [
    ("Email", re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$"), "email-like sample values"),
    ("GSTIN", re.compile(r"^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][1-9A-Z]Z[0-9A-Z]$"), "GSTIN sample values"),
    ("PAN", re.compile(r"^[A-Z]{5}[0-9]{4}[A-Z]$"), "PAN sample values"),
]


def _normalized_name(column_name: str) -> str:
    return re.sub(r"[^a-z0-9_]+", "_", column_name.lower()).strip("_")


def _value_match_ratio(values: list[Any], pattern: re.Pattern[str]) -> float:
    non_empty = [str(v).strip().upper() for v in values if v is not None and str(v).strip()]
    if not non_empty:
        return 0.0
    checked = non_empty[:10]
    return sum(1 for value in checked if pattern.match(value)) / len(checked)


def infer_semantic_type(
    column_name: str,
    sample_values: list[Any] | None = None,
    inferred_type: str | None = None,
) -> SemanticResult:
    """Infer business meaning from a field name plus a few sample values."""
    sample_values = sample_values or []
    normalized = _normalized_name(column_name)

    for semantic_type, patterns, reason in SEMANTIC_PATTERNS:
        if any(re.search(pattern, normalized, re.IGNORECASE) for pattern in patterns):
            confidence = 0.88
            if inferred_type in {"integer", "float"} and semantic_type == "CurrencyAmount":
                confidence = 0.94
            return SemanticResult(semantic_type, confidence, reason)

    for semantic_type, pattern, reason in VALUE_PATTERNS:
        ratio = _value_match_ratio(sample_values, pattern)
        if ratio >= 0.6:
            return SemanticResult(semantic_type, round(0.75 + (ratio * 0.2), 2), reason)

    if normalized.endswith("_id") or normalized == "id":
        return SemanticResult("Identifier", 0.72, "identifier-style column name")

    if inferred_type in {"date", "datetime"}:
        return SemanticResult("Date", 0.65, "technical date type")

    if inferred_type == "boolean":
        return SemanticResult("BooleanFlag", 0.65, "technical boolean type")

    return SemanticResult("Text", 0.45, "fallback semantic type")
