from datetime import datetime, timezone
from sqlalchemy import String, Integer, Boolean, Text, DateTime, ForeignKey, Float
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base

DEFAULT_PROFILING_STATUS = {
    "schema_validated": False,
    "data_cleaned": False,
    "reviewed_by": None,
}


class SourceField(Base):
    __tablename__ = "source_field"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    source_table_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("source_table.id", ondelete="CASCADE"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    display_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    inferred_type: Mapped[str] = mapped_column(String(50), nullable=False, default="string")
    semantic_type: Mapped[str | None] = mapped_column(String(100), nullable=True)
    semantic_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    semantic_confirmed: Mapped[bool] = mapped_column(Boolean, default=False)
    semantic_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    nullable: Mapped[bool] = mapped_column(Boolean, default=True)
    is_pii: Mapped[bool] = mapped_column(Boolean, default=False)
    pii_type: Mapped[str | None] = mapped_column(String(50), nullable=True)
    pii_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    pii_confirmed: Mapped[bool] = mapped_column(Boolean, default=False)
    pii_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    unique_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    null_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    sample_values: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_primary_key_candidate: Mapped[bool] = mapped_column(Boolean, default=False)
    is_foreign_key_hint: Mapped[bool] = mapped_column(Boolean, default=False)
    fk_reference_table: Mapped[str | None] = mapped_column(String(255), nullable=True)
    fk_reference_field: Mapped[str | None] = mapped_column(String(255), nullable=True)
    fk_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    fk_confirmed: Mapped[bool] = mapped_column(Boolean, default=False)
    review_status: Mapped[str] = mapped_column(String(30), nullable=False, default="pending")
    override_value: Mapped[str | None] = mapped_column(Text, nullable=True)
    reviewed_by_user: Mapped[str | None] = mapped_column(String(255), nullable=True)
    llm_model_used: Mapped[str | None] = mapped_column(String(100), nullable=True)
    profiling_status: Mapped[dict] = mapped_column(
        JSONB,
        nullable=False,
        default=lambda: DEFAULT_PROFILING_STATUS.copy(),
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    source_table = relationship("SourceTable", back_populates="fields")
