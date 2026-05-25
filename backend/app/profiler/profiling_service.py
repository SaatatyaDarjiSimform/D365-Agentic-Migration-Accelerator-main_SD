"""M2 profiling orchestration."""

import json

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models import Migration, SourceField, SourceTable
from app.profiler.fk_engine import FieldRef, suggest_foreign_keys
from app.profiler.llm_client import infer_with_ollama, mask_sample
from app.profiler.pii_engine import detect_hybrid_pii
from app.profiler.semantic_engine import infer_semantic_type


def _parse_sample_values(raw: str | None) -> list:
    if not raw:
        return []
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        return []
    return parsed if isinstance(parsed, list) else []


def _should_call_llm(semantic_type: str, confidence: float) -> bool:
    if semantic_type in {"Text", "Identifier"}:
        return True
    return confidence < settings.llm_confidence_threshold


def _field_context(source_table: SourceTable, field: SourceField, sample_values: list) -> dict:
    non_empty = [value for value in sample_values if value is not None and str(value).strip()]
    unique_ratio = len({str(value) for value in non_empty}) / max(len(non_empty), 1)
    null_ratio = 1 - (len(non_empty) / max(len(sample_values), 1)) if sample_values else 0

    return {
        "table_name": source_table.name,
        "column_name": field.name,
        "inferred_type": field.inferred_type,
        "sample_values": [mask_sample(value) for value in non_empty[:5]],
        "unique_ratio": round(unique_ratio, 3),
        "null_ratio": round(null_ratio, 3),
    }


class ProfilingService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def profile_migration(self, migration_id: str) -> dict:
        migration = await self.db.get(Migration, migration_id)
        if not migration:
            raise ValueError(f"Migration {migration_id} not found")

        stmt = (
            select(SourceTable, SourceField)
            .join(SourceField, SourceField.source_table_id == SourceTable.id)
            .where(SourceTable.migration_id == migration_id)
            .order_by(SourceTable.name, SourceField.name)
        )
        rows = (await self.db.execute(stmt)).all()

        field_refs: list[FieldRef] = []
        pii_count = 0

        for source_table, field in rows:
            sample_values = _parse_sample_values(field.sample_values)
            semantic = infer_semantic_type(field.name, sample_values, field.inferred_type)
            pii = detect_hybrid_pii(field.name, sample_values)
            llm = None

            if _should_call_llm(semantic.semantic_type, semantic.confidence):
                llm = await infer_with_ollama(_field_context(source_table, field, sample_values))
                if llm and llm.confidence >= semantic.confidence:
                    semantic_type = llm.semantic_type
                    semantic_confidence = llm.confidence
                    semantic_reason = llm.reason
                    llm_model_used = llm.model
                else:
                    semantic_type = semantic.semantic_type
                    semantic_confidence = semantic.confidence
                    semantic_reason = semantic.reason
                    llm_model_used = None
            else:
                semantic_type = semantic.semantic_type
                semantic_confidence = semantic.confidence
                semantic_reason = semantic.reason
                llm_model_used = None

            is_pii = pii.is_pii
            pii_type = pii.pii_type
            pii_confidence = pii.confidence
            pii_reason = pii.reason

            if llm and llm.is_pii and not is_pii:
                is_pii = True
                pii_type = llm.pii_type
                pii_confidence = max(0.7, llm.confidence)
                pii_reason = f"Local LLM context: {llm.reason}"

            field.semantic_type = semantic_type
            field.semantic_confidence = semantic_confidence
            field.semantic_reason = semantic_reason
            field.is_pii = is_pii
            field.pii_type = pii_type
            field.pii_confidence = pii_confidence
            field.pii_reason = pii_reason
            field.llm_model_used = llm_model_used
            field.review_status = "pending"
            field.profiling_status = {
                **(field.profiling_status or {}),
                "schema_validated": True,
                "reviewed_by": "agent_unreviewed",
            }

            if is_pii:
                pii_count += 1

            field_refs.append(
                FieldRef(
                    table_id=source_table.id,
                    table_name=source_table.name,
                    field_id=field.id,
                    field_name=field.name,
                    semantic_type=semantic_type,
                )
            )

        fk_suggestions = suggest_foreign_keys(field_refs)
        by_field_id = {suggestion.field_id: suggestion for suggestion in fk_suggestions}

        for _, field in rows:
            suggestion = by_field_id.get(field.id)
            if not suggestion:
                continue
            field.is_foreign_key_hint = True
            field.fk_reference_table = suggestion.reference_table
            field.fk_reference_field = suggestion.reference_field
            field.fk_confidence = suggestion.confidence

        table_ids = {source_table.id for source_table, _ in rows}
        for table_id in table_ids:
            table_fields = [field for source_table, field in rows if source_table.id == table_id]
            table = next(source_table for source_table, _ in rows if source_table.id == table_id)
            table.pii_score = round(
                sum(1 for field in table_fields if field.is_pii) / max(len(table_fields), 1),
                3,
            )

        await self.db.commit()

        return {
            "migration_id": migration_id,
            "fields_profiled": len(rows),
            "pii_fields_detected": pii_count,
            "fk_suggestions": len(fk_suggestions),
        }
