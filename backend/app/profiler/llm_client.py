"""Local Ollama client for free semantic profiling."""

import json
import re
from dataclasses import dataclass
from typing import Any

import httpx

from app.config import settings


@dataclass(frozen=True)
class LLMProfileResult:
    semantic_type: str
    confidence: float
    is_pii: bool
    pii_type: str | None
    reason: str
    model: str


ALLOWED_SEMANTIC_TYPES = {
    "Text",
    "Email",
    "Phone",
    "CurrencyAmount",
    "CurrencyCode",
    "BooleanFlag",
    "Date",
    "VendorAccount",
    "CustomerAccount",
    "LedgerAccount",
    "InvoiceNumber",
    "GSTIN",
    "PAN",
    "Aadhaar",
    "Address",
    "Name",
    "Identifier",
}


def mask_sample(value: Any) -> str:
    text = str(value)
    if "@" in text:
        local, _, domain = text.partition("@")
        return f"{local[:1]}***@{domain}"
    digits = re.sub(r"\D", "", text)
    if len(digits) >= 7:
        return text.replace(digits[2:-2], "*" * max(len(digits) - 4, 2))
    if len(text) > 12:
        return f"{text[:3]}***{text[-3:]}"
    return text


def _extract_json(text: str) -> dict | None:
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    match = re.search(r"\{.*\}", text, flags=re.DOTALL)
    if not match:
        return None
    try:
        return json.loads(match.group(0))
    except json.JSONDecodeError:
        return None


def _build_prompt(context: dict) -> str:
    return f"""
You are an ERP migration metadata profiler.
Classify one source field into a semantic business type.

Allowed semantic_type values:
{", ".join(sorted(ALLOWED_SEMANTIC_TYPES))}

Return STRICT JSON only with these keys:
semantic_type, confidence, is_pii, pii_type, reason

Rules:
- confidence must be between 0 and 1.
- pii_type must be null when is_pii is false.
- Do not invent table relationships.
- Prefer Text when there is not enough evidence.
- Keep reason under 160 characters.

Input:
{json.dumps(context, indent=2)}
""".strip()


async def infer_with_ollama(context: dict) -> LLMProfileResult | None:
    if not settings.ollama_enabled:
        return None

    prompt = _build_prompt(context)
    payload = {
        "model": settings.ollama_model,
        "prompt": prompt,
        "stream": False,
        "format": "json",
        "options": {"temperature": 0.1},
    }

    try:
        async with httpx.AsyncClient(timeout=settings.ollama_timeout_seconds) as client:
            response = await client.post(
                f"{settings.ollama_base_url.rstrip('/')}/api/generate",
                json=payload,
            )
            response.raise_for_status()
    except Exception:
        return None

    body = response.json()
    parsed = _extract_json(str(body.get("response", "")))
    if not parsed:
        return None

    semantic_type = str(parsed.get("semantic_type") or "Text")
    if semantic_type not in ALLOWED_SEMANTIC_TYPES:
        semantic_type = "Text"

    try:
        confidence = float(parsed.get("confidence", 0.0))
    except (TypeError, ValueError):
        confidence = 0.0
    confidence = max(0.0, min(confidence, 1.0))

    is_pii = bool(parsed.get("is_pii", False))
    pii_type = parsed.get("pii_type") if is_pii else None
    reason = str(parsed.get("reason") or "Local LLM semantic inference")

    return LLMProfileResult(
        semantic_type=semantic_type,
        confidence=confidence,
        is_pii=is_pii,
        pii_type=str(pii_type) if pii_type else None,
        reason=reason[:500],
        model=settings.ollama_model,
    )
