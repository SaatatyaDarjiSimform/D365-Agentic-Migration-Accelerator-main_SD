from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional


class MigrationCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    customer_co_id: str = Field(..., min_length=1)
    description: Optional[str] = None
    source_adapter_type: str = Field(default="csv")
    source_config: dict = Field(default_factory=dict)
    target_env: str = Field(..., min_length=1)
    selected_modules: list[str] = Field(default_factory=list)


class MigrationResponse(BaseModel):
    id: str
    name: str
    customer_co_id: str
    description: Optional[str]
    source_adapter_type: str
    source_config: Optional[str]
    target_env: str
    selected_modules: Optional[str]
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class MigrationSummary(BaseModel):
    id: str
    name: str
    source_adapter_type: str
    status: str
    table_count: int = 0
    total_rows: int = 0
    pii_field_count: int = 0
    created_at: datetime