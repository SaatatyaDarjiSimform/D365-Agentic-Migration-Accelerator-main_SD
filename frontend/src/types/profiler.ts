export interface ProfiledField {
  id: string;
  name: string;
  display_name?: string | null;
  inferred_type: string;
  semantic_type?: string | null;
  semantic_confidence?: number | null;
  semantic_confirmed?: boolean;
  semantic_reason?: string | null;
  is_pii?: boolean;
  pii_type?: string | null;
  pii_confidence?: number | null;
  pii_confirmed?: boolean;
  pii_reason?: string | null;
  fk_reference_table?: string | null;
  fk_reference_field?: string | null;
  fk_confidence?: number | null;
  fk_confirmed?: boolean;
  sample_values?: string[];
  nullable?: boolean;
  conflict?: boolean;
  candidate_types?: string[];
  review_status?: "pending" | "approved" | "rejected" | string;
  override_value?: string | null;
  reviewed_by_user?: string | null;
  llm_model_used?: string | null;
}

export interface ProfiledTable {
  table_id: string;
  table_name: string;
  display_name?: string | null;
  fields: ProfiledField[];
}

export interface ProfilingResults {
  migration_id: string;
  tables: ProfiledTable[];
}
