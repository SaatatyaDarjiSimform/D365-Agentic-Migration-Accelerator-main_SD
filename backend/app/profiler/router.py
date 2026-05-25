"""M2 profiler API routes."""

import json

from pydantic import BaseModel
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import SourceField, SourceTable
from app.profiler.profiling_service import ProfilingService
from app.schemas.source import SourceFieldResponse

router = APIRouter(prefix="/api/profiler", tags=["profiler"])


class PIIConfirmationRequest(BaseModel):
    is_pii: bool
    pii_type: str | None = None
    reviewed_by_user: str | None = None


class SemanticConfirmationRequest(BaseModel):
    semantic_type: str
    reviewed_by_user: str | None = None


class FKConfirmationRequest(BaseModel):
    confirmed: bool = False
    reference_table: str | None = None
    reference_field: str | None = None
    fk_reference_field: str | None = None
    reviewed_by_user: str | None = None


def _sample_values(raw: str | None) -> list[str]:
    if not raw:
        return []
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        return []
    if not isinstance(parsed, list):
        return []
    return [str(value) for value in parsed]


def _candidate_types(field: SourceField) -> list[str]:
    options = ["Text"]
    for value in [field.semantic_type, field.pii_type]:
        if value and value not in options:
            options.append(value)
    if field.inferred_type in {"date", "datetime"} and "Date" not in options:
        options.append("Date")
    if field.inferred_type == "boolean" and "BooleanFlag" not in options:
        options.append("BooleanFlag")
    return options


def _has_conflict(field: SourceField) -> bool:
    if field.is_pii and not field.semantic_type:
        return True
    if field.is_pii and field.semantic_type == "Text":
        return True
    if field.inferred_type in {"integer", "float"} and field.semantic_type in {"Email", "Phone", "Name"}:
        return True
    return False


def _field_payload(field: SourceField) -> dict:
    reference = None
    if field.fk_reference_table and field.fk_reference_field:
        reference = f"{field.fk_reference_table}.{field.fk_reference_field}"
    elif field.fk_reference_field:
        reference = field.fk_reference_field

    return {
        "id": field.id,
        "name": field.name,
        "display_name": field.display_name,
        "inferred_type": field.inferred_type,
        "semantic_type": field.semantic_type,
        "semantic_confidence": field.semantic_confidence,
        "semantic_confirmed": field.semantic_confirmed,
        "semantic_reason": field.semantic_reason,
        "is_pii": field.is_pii,
        "pii_type": field.pii_type,
        "pii_confidence": field.pii_confidence,
        "pii_confirmed": field.pii_confirmed,
        "pii_reason": field.pii_reason,
        "fk_reference_table": field.fk_reference_table,
        "fk_reference_field": reference,
        "fk_confidence": field.fk_confidence,
        "fk_confirmed": field.fk_confirmed,
        "review_status": field.review_status,
        "override_value": field.override_value,
        "reviewed_by_user": field.reviewed_by_user,
        "llm_model_used": field.llm_model_used,
        "sample_values": _sample_values(field.sample_values),
        "nullable": field.nullable,
        "conflict": _has_conflict(field),
        "candidate_types": _candidate_types(field),
    }


@router.post("/migrations/{migration_id}/run")
async def run_profile(migration_id: str, db: AsyncSession = Depends(get_db)):
    service = ProfilingService(db)
    try:
        return await service.profile_migration(migration_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/migrations/{migration_id}/fields", response_model=list[SourceFieldResponse])
async def get_profiled_fields(migration_id: str, db: AsyncSession = Depends(get_db)):
    stmt = (
        select(SourceField)
        .join(SourceTable, SourceTable.id == SourceField.source_table_id)
        .where(SourceTable.migration_id == migration_id)
        .order_by(SourceTable.name, SourceField.name)
    )
    result = await db.execute(stmt)
    return result.scalars().all()


@router.get("/migrations/{migration_id}/results")
async def get_profiling_results(migration_id: str, db: AsyncSession = Depends(get_db)):
    stmt = (
        select(SourceTable, SourceField)
        .join(SourceField, SourceField.source_table_id == SourceTable.id)
        .where(SourceTable.migration_id == migration_id)
        .order_by(SourceTable.name, SourceField.name)
    )
    rows = (await db.execute(stmt)).all()

    grouped: dict[str, dict] = {}
    for table, field in rows:
        table_payload = grouped.setdefault(
            table.id,
            {
                "table_id": table.id,
                "table_name": table.name,
                "display_name": table.display_name,
                "fields": [],
            },
        )
        table_payload["fields"].append(_field_payload(field))

    return {"migration_id": migration_id, "tables": list(grouped.values())}


@router.put("/fields/{field_id}/semantic-confirm", response_model=SourceFieldResponse)
async def confirm_semantic_type(
    field_id: str,
    data: SemanticConfirmationRequest,
    db: AsyncSession = Depends(get_db),
):
    field = await db.get(SourceField, field_id)
    if not field:
        raise HTTPException(status_code=404, detail="Field not found")

    field.semantic_type = data.semantic_type
    field.semantic_confirmed = True
    field.semantic_confidence = 1.0
    field.override_value = data.semantic_type
    field.review_status = "approved"
    field.reviewed_by_user = data.reviewed_by_user
    field.profiling_status = {
        **(field.profiling_status or {}),
        "reviewed_by": "human",
    }
    await db.commit()
    await db.refresh(field)
    return field


@router.put("/fields/{field_id}/pii-confirmation", response_model=SourceFieldResponse)
async def confirm_pii(
    field_id: str,
    data: PIIConfirmationRequest,
    db: AsyncSession = Depends(get_db),
):
    field = await db.get(SourceField, field_id)
    if not field:
        raise HTTPException(status_code=404, detail="Field not found")

    field.is_pii = data.is_pii
    field.pii_type = data.pii_type if data.is_pii else None
    field.pii_confirmed = True
    field.review_status = "approved"
    field.reviewed_by_user = data.reviewed_by_user
    field.profiling_status = {
        **(field.profiling_status or {}),
        "reviewed_by": "human",
    }
    await db.commit()
    await db.refresh(field)
    return field


@router.put("/fields/{field_id}/pii-confirm", response_model=SourceFieldResponse)
async def confirm_pii_short(
    field_id: str,
    data: PIIConfirmationRequest,
    db: AsyncSession = Depends(get_db),
):
    return await confirm_pii(field_id, data, db)


@router.put("/fields/{field_id}/fk-confirmation", response_model=SourceFieldResponse)
async def confirm_fk(
    field_id: str,
    data: FKConfirmationRequest,
    db: AsyncSession = Depends(get_db),
):
    field = await db.get(SourceField, field_id)
    if not field:
        raise HTTPException(status_code=404, detail="Field not found")

    reference_field = data.reference_field or data.fk_reference_field
    field.fk_confirmed = data.confirmed
    field.is_foreign_key_hint = data.confirmed
    field.fk_reference_table = data.reference_table if data.confirmed else None
    field.fk_reference_field = reference_field if data.confirmed else None
    field.review_status = "approved" if data.confirmed else field.review_status
    field.reviewed_by_user = data.reviewed_by_user
    field.profiling_status = {
        **(field.profiling_status or {}),
        "reviewed_by": "human",
    }
    await db.commit()
    await db.refresh(field)
    return field


@router.put("/fields/{field_id}/fk-confirm", response_model=SourceFieldResponse)
async def confirm_fk_short(
    field_id: str,
    data: FKConfirmationRequest,
    db: AsyncSession = Depends(get_db),
):
    data.confirmed = data.fk_reference_field is not None or data.reference_field is not None
    return await confirm_fk(field_id, data, db)
