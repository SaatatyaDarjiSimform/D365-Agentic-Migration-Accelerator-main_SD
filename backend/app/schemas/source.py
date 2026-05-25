from pydantic import BaseModel, Field
from typing import Literal, Optional


class FieldProfilingStatus(BaseModel):
    schema_validated: bool = False
    data_cleaned: bool = False
    reviewed_by: Literal["agent", "agent_unreviewed", "human"] | None = None


class SourceTableResponse(BaseModel):
    id: str
    name: str
    display_name: Optional[str]
    module: Optional[str]
    submodule: Optional[str]
    target_table: Optional[str]
    row_count: int
    pii_score: float
    quality_score: Optional[float]
    file_path: Optional[str]
    file_size_bytes: Optional[int]
    detected_delimiter: Optional[str]
    detected_encoding: Optional[str]
    model_config = {"from_attributes": True}


class SourceFieldResponse(BaseModel):
    id: str
    source_table_id: str
    name: str
    display_name: Optional[str]
    inferred_type: str
    semantic_type: Optional[str]
    semantic_confidence: Optional[float]
    semantic_confirmed: bool
    semantic_reason: Optional[str]
    nullable: bool
    is_pii: bool
    pii_type: Optional[str]
    pii_confidence: Optional[float]
    pii_confirmed: bool
    pii_reason: Optional[str]
    unique_count: Optional[int]
    null_count: Optional[int]
    sample_values: Optional[str]
    is_primary_key_candidate: bool
    is_foreign_key_hint: bool
    fk_reference_table: Optional[str]
    fk_reference_field: Optional[str]
    fk_confidence: Optional[float]
    fk_confirmed: bool
    review_status: str
    override_value: Optional[str]
    reviewed_by_user: Optional[str]
    llm_model_used: Optional[str]
    profiling_status: FieldProfilingStatus
    model_config = {"from_attributes": True}


class CSVUploadResponse(BaseModel):
    filename: str
    table_name: str
    row_count: int
    column_count: int
    file_size_bytes: int
    detected_delimiter: str
    detected_encoding: str
    detected_adapter_type: str = "csv"
    discriminator_column: Optional[str] = None
    sheet_names: list[str] = []
    sheet_count: int = 0
    file_path: str = ""
    file_hash: Optional[str] = None  # NEW: SHA-256 of file content


class ConnectionResponse(BaseModel):
    success: bool
    message: str
    tables_discovered: int = 0
    error: Optional[str] = None


class SchemaExtractionResult(BaseModel):
    tables_processed: int
    fields_processed: int
    errors: list[dict] = []


class ModuleUpdateRequest(BaseModel):
    module: Optional[str] = None
    submodule: Optional[str] = None
    target_table: Optional[str] = None


class AdapterTypeResponse(BaseModel):
    type: str
    label: str
    status: str
    config_schema: dict


class D365SubmoduleResponse(BaseModel):
    name: str
    tables: list[str] = []


class ERPModuleResponse(BaseModel):
    name: str
    submodules: list[D365SubmoduleResponse]


class SampleRowsResponse(BaseModel):
    table: str
    row_count: int
    columns: list[str]
    data: list[dict]


class DuplicateCheckResult(BaseModel):
    """Result of duplicate file check."""
    is_duplicate: bool
    existing_filename: Optional[str] = None
    existing_submodule: Optional[str] = None
    file_hash: Optional[str] = None
