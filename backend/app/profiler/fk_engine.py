"""Foreign-key suggestion helpers."""

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class FieldRef:
    table_id: str
    table_name: str
    field_id: str
    field_name: str
    semantic_type: str | None


@dataclass(frozen=True)
class ForeignKeySuggestion:
    field_id: str
    reference_table: str
    reference_field: str
    confidence: float


def _normalize(value: str) -> str:
    value = value.lower()
    value = re.sub(r"[^a-z0-9]+", "_", value).strip("_")
    return value


def _base_identifier_name(field_name: str) -> str:
    name = _normalize(field_name)
    for suffix in ("_id", "_no", "_num", "_code", "_account", "id"):
        if name.endswith(suffix):
            return name[: -len(suffix)].strip("_")
    return name


def suggest_foreign_keys(fields: list[FieldRef]) -> list[ForeignKeySuggestion]:
    suggestions: list[ForeignKeySuggestion] = []
    candidate_keys = [
        field for field in fields
        if _normalize(field.field_name) in {"id", f"{_normalize(field.table_name)}_id"}
        or field.semantic_type in {"CustomerAccount", "VendorAccount", "LedgerAccount"}
    ]

    for field in fields:
        field_base = _base_identifier_name(field.field_name)
        if not field_base or field.field_name.lower() == "id":
            continue

        best: ForeignKeySuggestion | None = None
        for candidate in candidate_keys:
            if candidate.table_id == field.table_id:
                continue

            table_base = _base_identifier_name(candidate.table_name)
            candidate_base = _base_identifier_name(candidate.field_name)
            same_semantic = field.semantic_type and field.semantic_type == candidate.semantic_type

            confidence = 0.0
            if same_semantic:
                confidence = 0.86
            elif field_base in {table_base, candidate_base}:
                confidence = 0.78
            elif table_base and table_base in field_base:
                confidence = 0.68

            if confidence and (best is None or confidence > best.confidence):
                best = ForeignKeySuggestion(
                    field_id=field.field_id,
                    reference_table=candidate.table_name,
                    reference_field=candidate.field_name,
                    confidence=confidence,
                )

        if best:
            suggestions.append(best)

    return suggestions
