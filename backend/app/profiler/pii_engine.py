"""Hybrid PII detection using deterministic rules and optional Presidio."""

from dataclasses import dataclass
from typing import Any

from app.utils.pii_detection import detect_pii_field


@dataclass(frozen=True)
class PIIResult:
    is_pii: bool
    pii_type: str | None
    confidence: float
    reason: str


PRESIDIO_TYPE_MAP = {
    "EMAIL_ADDRESS": "email",
    "PHONE_NUMBER": "phone",
    "CREDIT_CARD": "credit_card",
    "IBAN_CODE": "bank_account",
    "US_SSN": "ssn",
    "IN_PAN": "pan",
    "IN_AADHAAR": "aadhaar",
    "LOCATION": "address",
    "PERSON": "name",
}


_RECOGNIZERS = None
_RECOGNIZERS_FAILED = False


def _get_presidio_recognizers():
    global _RECOGNIZERS, _RECOGNIZERS_FAILED
    if _RECOGNIZERS or _RECOGNIZERS_FAILED:
        return _RECOGNIZERS
    try:
        from presidio_analyzer import Pattern, PatternRecognizer

        _RECOGNIZERS = [
            PatternRecognizer(
                supported_entity="EMAIL_ADDRESS",
                patterns=[Pattern("email", r"\b[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[A-Za-z]{2,}\b", 0.85)],
            ),
            PatternRecognizer(
                supported_entity="PHONE_NUMBER",
                patterns=[Pattern("phone", r"\b(?:\+?\d[\d\s().-]{7,}\d)\b", 0.65)],
            ),
            PatternRecognizer(
                supported_entity="CREDIT_CARD",
                patterns=[Pattern("credit_card", r"\b(?:\d[ -]*?){13,16}\b", 0.65)],
            ),
            PatternRecognizer(
                supported_entity="IN_AADHAAR",
                patterns=[Pattern("aadhaar", r"\b\d{4}\s?\d{4}\s?\d{4}\b", 0.75)],
            ),
            PatternRecognizer(
                supported_entity="IN_PAN",
                patterns=[Pattern("pan", r"\b[A-Z]{5}[0-9]{4}[A-Z]\b", 0.8)],
            ),
            PatternRecognizer(
                supported_entity="IBAN_CODE",
                patterns=[Pattern("bank_account", r"\b[A-Z]{2}\d{2}[A-Z0-9]{11,30}\b", 0.7)],
            ),
        ]
    except Exception:
        _RECOGNIZERS_FAILED = True
        return None
    return _RECOGNIZERS


def _presidio_detect(sample_values: list[Any]) -> PIIResult | None:
    recognizers = _get_presidio_recognizers()
    if not recognizers:
        return None

    text = "\n".join(str(value) for value in sample_values[:10] if value is not None)
    if not text.strip():
        return None

    results = []
    for recognizer in recognizers:
        try:
            results.extend(recognizer.analyze(text, [recognizer.supported_entities[0]]))
        except Exception:
            continue

    if not results:
        return None

    best = max(results, key=lambda item: item.score)
    pii_type = PRESIDIO_TYPE_MAP.get(best.entity_type, best.entity_type.lower())
    return PIIResult(
        is_pii=True,
        pii_type=pii_type,
        confidence=round(float(best.score), 2),
        reason=f"Presidio detected {best.entity_type}",
    )


def detect_hybrid_pii(column_name: str, sample_values: list[Any]) -> PIIResult:
    deterministic_is_pii, deterministic_type = detect_pii_field(column_name, sample_values)
    presidio = _presidio_detect(sample_values)

    if presidio and deterministic_is_pii:
        confidence = max(0.95, presidio.confidence)
        return PIIResult(
            is_pii=True,
            pii_type=deterministic_type or presidio.pii_type,
            confidence=confidence,
            reason=f"Column/name pattern and {presidio.reason}",
        )

    if deterministic_is_pii:
        return PIIResult(
            is_pii=True,
            pii_type=deterministic_type,
            confidence=0.9,
            reason="Column name or sample pattern matched deterministic PII rules",
        )

    if presidio:
        return presidio

    return PIIResult(
        is_pii=False,
        pii_type=None,
        confidence=0.0,
        reason="No PII pattern detected",
    )
