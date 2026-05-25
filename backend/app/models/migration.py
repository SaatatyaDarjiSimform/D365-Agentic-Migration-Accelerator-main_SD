import enum
from datetime import datetime, timezone
from sqlalchemy import String, Enum, DateTime, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base


class MigrationStatus(str, enum.Enum):
    DRAFT = "DRAFT"
    PROFILING = "PROFILING"
    MAPPING = "MAPPING"
    TRANSFORM = "TRANSFORM"
    LOADING = "LOADING"
    RECONCILING = "RECONCILING"
    DONE = "DONE"
    FAILED = "FAILED"


class Migration(Base):
    __tablename__ = "migration"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    customer_co_id: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_adapter_type: Mapped[str] = mapped_column(String(50), nullable=False)
    source_config: Mapped[str | None] = mapped_column(Text, nullable=True)
    target_env: Mapped[str] = mapped_column(String(255), nullable=False)
    selected_modules: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[MigrationStatus] = mapped_column(
        Enum(MigrationStatus), default=MigrationStatus.DRAFT
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc)
    )

    source_tables = relationship(
        "SourceTable", back_populates="migration", cascade="all, delete-orphan"
    )