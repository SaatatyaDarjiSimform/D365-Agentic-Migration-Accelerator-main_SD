export type MigrationStatus =
  | "DRAFT" | "PROFILING" | "MAPPING" | "TRANSFORM"
  | "LOADING" | "RECONCILING" | "DONE" | "FAILED";

export interface Migration {
  id: string;
  name: string;
  customer_co_id: string;
  description?: string;
  source_adapter_type: string;
  source_config?: string;
  target_env: string;
  selected_modules?: string;
  status: MigrationStatus;
  created_at: string;
  updated_at: string;
}

export interface MigrationSummary {
  id: string;
  name: string;
  source_adapter_type: string;
  status: MigrationStatus;
  table_count: number;
  total_rows: number;
  pii_field_count: number;
  created_at: string;
}

export interface AdapterType {
  type: string;
  label: string;
  status: string;
  config_schema: { fields: AdapterConfigField[] };
}

export interface AdapterConfigField {
  name: string;
  type: "text" | "select" | "boolean" | "keyvault_ref";
  label: string;
  required: boolean;
  default?: string | boolean;
  options?: string[];
}

export interface CSVUploadResponse {
  filename: string;
  table_name: string;
  row_count: number;
  column_count: number;
  file_size_bytes: number;
  detected_delimiter: string;
  detected_encoding: string;
  detected_adapter_type: "csv" | "csv_multi" | "excel";
  discriminator_column?: string;
  sheet_names: string[];
  sheet_count: number;
  file_path: string;
  file_hash?: string;
}

export interface SourceTableDB {
  id: string;
  name: string;
  display_name?: string;
  module?: string;
  submodule?: string;
  target_table?: string;
  row_count: number;
  pii_score: number;
  quality_score?: number;
  file_path?: string;
  file_size_bytes?: number;
  detected_delimiter?: string;
  detected_encoding?: string;
}

export interface FieldProfilingStatus {
  schema_validated: boolean;
  data_cleaned: boolean;
  reviewed_by: "agent" | "agent_unreviewed" | "human" | null;
}

export interface SourceFieldDB {
  id: string;
  source_table_id: string;
  name: string;
  display_name?: string;
  inferred_type: string;
  semantic_type?: string;
  semantic_confidence?: number;
  semantic_confirmed: boolean;
  semantic_reason?: string;
  nullable: boolean;
  is_pii: boolean;
  pii_type?: string;
  pii_confidence?: number;
  pii_confirmed: boolean;
  pii_reason?: string;
  unique_count?: number;
  null_count?: number;
  sample_values?: string;
  is_primary_key_candidate: boolean;
  is_foreign_key_hint: boolean;
  fk_reference_table?: string;
  fk_reference_field?: string;
  fk_confidence?: number;
  fk_confirmed: boolean;
  review_status: string;
  override_value?: string;
  reviewed_by_user?: string;
  llm_model_used?: string;
  profiling_status: FieldProfilingStatus;
}

export interface ProfilingRunResult {
  migration_id: string;
  fields_profiled: number;
  pii_fields_detected: number;
  fk_suggestions: number;
}

export interface SchemaExtractionResult {
  tables_processed: number;
  fields_processed: number;
  errors: Array<{ table?: string; file?: string; error: string }>;
}

export interface D365Submodule {
  name: string;
  tables: string[];
}

export interface ERPModule {
  name: string;
  submodules: D365Submodule[];
}

export const SOURCE_ERP_OPTIONS = [
  { value: "csv",   label: "CSV",      ready: true },
  { value: "sap",   label: "SAP",      ready: false },
  { value: "odbc",  label: "ODBC",     ready: false },
  { value: "rest",  label: "REST API", ready: false },
  { value: "tally", label: "Tally",    ready: false },
] as const;
