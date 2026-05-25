"""Migration CRUD endpoints — includes DB-backed table list and delete."""

import uuid
import shutil
import json
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.database import get_db
from app.models import Migration, MigrationStatus, SourceTable, SourceField
from app.schemas.migration import (
    MigrationCreate, MigrationResponse, MigrationSummary,
)
from app.schemas.source import SourceTableResponse, SourceFieldResponse

router = APIRouter(prefix="/api/migrations", tags=["migrations"])


@router.post("", response_model=MigrationResponse, status_code=201)
async def create_migration(data: MigrationCreate, db: AsyncSession = Depends(get_db)):
    migration = Migration(
        id=str(uuid.uuid4()),
        name=data.name,
        customer_co_id=data.customer_co_id,
        description=data.description,
        source_adapter_type=data.source_adapter_type,
        source_config=json.dumps(data.source_config),
        target_env=data.target_env,
        selected_modules=json.dumps(data.selected_modules) if data.selected_modules else None,
        status=MigrationStatus.DRAFT,
    )
    db.add(migration)
    await db.commit()
    await db.refresh(migration)
    return migration


@router.get("", response_model=list[MigrationSummary])
async def list_migrations(db: AsyncSession = Depends(get_db)):
    stmt = select(Migration).order_by(Migration.created_at.desc())
    result = await db.execute(stmt)
    migrations = result.scalars().all()

    summaries = []
    for m in migrations:
        tc = (await db.execute(
            select(func.count()).where(SourceTable.migration_id == m.id)
        )).scalar() or 0
        rc = (await db.execute(
            select(func.coalesce(func.sum(SourceTable.row_count), 0)).where(SourceTable.migration_id == m.id)
        )).scalar() or 0
        pc = (await db.execute(
            select(func.count()).where(
                SourceField.is_pii == True,
                SourceField.source_table_id.in_(
                    select(SourceTable.id).where(SourceTable.migration_id == m.id)
                ),
            )
        )).scalar() or 0

        summaries.append(MigrationSummary(
            id=m.id, name=m.name, source_adapter_type=m.source_adapter_type,
            status=m.status.value, table_count=tc, total_rows=rc,
            pii_field_count=pc, created_at=m.created_at,
        ))
    return summaries


@router.get("/{migration_id}", response_model=MigrationResponse)
async def get_migration(migration_id: str, db: AsyncSession = Depends(get_db)):
    migration = await db.get(Migration, migration_id)
    if not migration:
        raise HTTPException(status_code=404, detail="Migration not found")
    return migration


@router.delete("/{migration_id}", status_code=200)
async def delete_migration(migration_id: str, db: AsyncSession = Depends(get_db)):
    """Delete a migration and all its associated data (tables, fields, files)."""
    migration = await db.get(Migration, migration_id)
    if not migration:
        raise HTTPException(status_code=404, detail="Migration not found")

    table_ids_stmt = select(SourceTable.id).where(SourceTable.migration_id == migration_id)
    table_ids = [r[0] for r in (await db.execute(table_ids_stmt)).all()]
    if table_ids:
        await db.execute(
            SourceField.__table__.delete().where(SourceField.source_table_id.in_(table_ids))
        )

    await db.execute(
        SourceTable.__table__.delete().where(SourceTable.migration_id == migration_id)
    )

    await db.delete(migration)
    await db.commit()

    from app.config import settings
    from pathlib import Path
    upload_dir = Path(settings.upload_dir) / migration_id
    if upload_dir.exists():
        try:
            shutil.rmtree(upload_dir)
        except Exception:
            pass

    return {"status": "deleted", "migration_id": migration_id}


@router.get("/{migration_id}/tables", response_model=list[SourceTableResponse])
async def get_migration_tables(migration_id: str, db: AsyncSession = Depends(get_db)):
    stmt = (select(SourceTable)
            .where(SourceTable.migration_id == migration_id)
            .order_by(SourceTable.name))
    result = await db.execute(stmt)
    return result.scalars().all()


@router.get("/{migration_id}/tables/{table_id}/fields", response_model=list[SourceFieldResponse])
async def get_table_fields(migration_id: str, table_id: str,
                           db: AsyncSession = Depends(get_db)):
    stmt = (select(SourceField)
            .where(SourceField.source_table_id == table_id)
            .order_by(SourceField.name))
    result = await db.execute(stmt)
    return result.scalars().all()