from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import DeclarativeBase
from app.config import settings

engine = create_async_engine(settings.database_url, echo=False, pool_size=20, max_overflow=10)
async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


class Base(DeclarativeBase):
    pass

async def get_db():
    async with async_session() as session:
        try:
            yield session
        finally:
            await session.close()

async def _migrate_source_field_profiling(conn) -> None:
    await conn.execute(
        text(
            """
            ALTER TABLE source_field
            ADD COLUMN IF NOT EXISTS semantic_type VARCHAR(100),
            ADD COLUMN IF NOT EXISTS semantic_confidence DOUBLE PRECISION,
            ADD COLUMN IF NOT EXISTS semantic_confirmed BOOLEAN NOT NULL DEFAULT false,
            ADD COLUMN IF NOT EXISTS semantic_reason TEXT,
            ADD COLUMN IF NOT EXISTS pii_confidence DOUBLE PRECISION,
            ADD COLUMN IF NOT EXISTS pii_confirmed BOOLEAN NOT NULL DEFAULT false,
            ADD COLUMN IF NOT EXISTS pii_reason TEXT,
            ADD COLUMN IF NOT EXISTS fk_confidence DOUBLE PRECISION,
            ADD COLUMN IF NOT EXISTS fk_confirmed BOOLEAN NOT NULL DEFAULT false,
            ADD COLUMN IF NOT EXISTS review_status VARCHAR(30) NOT NULL DEFAULT 'pending',
            ADD COLUMN IF NOT EXISTS override_value TEXT,
            ADD COLUMN IF NOT EXISTS reviewed_by_user VARCHAR(255),
            ADD COLUMN IF NOT EXISTS llm_model_used VARCHAR(100)
            """
        )
    )

    result = await conn.execute(
        text(
            """
            SELECT column_name
            FROM information_schema.columns
            WHERE table_name = 'source_field'
              AND column_name IN ('profiled', 'profiling_status')
            """
        )
    )
    cols = {row[0] for row in result}

    if "profiling_status" not in cols:
        await conn.execute(
            text(
                """
                ALTER TABLE source_field
                ADD COLUMN profiling_status JSONB NOT NULL
                DEFAULT '{"schema_validated": false, "data_cleaned": false, "reviewed_by": null}'::jsonb
                """
            )
        )

    if "profiled" in cols:
        await conn.execute(
            text(
                """
                UPDATE source_field
                SET profiling_status = jsonb_build_object(
                    'schema_validated', profiled,
                    'data_cleaned', profiled,
                    'reviewed_by', NULL
                )
                WHERE profiled = true
                """
            )
        )
        await conn.execute(text("ALTER TABLE source_field DROP COLUMN profiled"))

    await conn.execute(
        text(
            """
            UPDATE source_field
            SET profiling_status = profiling_status || '{"reviewed_by": null}'::jsonb
            WHERE NOT (profiling_status ? 'reviewed_by')
            """
        )
    )


async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        await _migrate_source_field_profiling(conn)
