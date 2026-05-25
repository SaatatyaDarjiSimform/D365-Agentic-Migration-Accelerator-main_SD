import axios from "axios";
import type {
  Migration, MigrationSummary, AdapterType,
  CSVUploadResponse, SchemaExtractionResult,
  SourceTableDB, SourceFieldDB, ERPModule, ProfilingRunResult,
} from "../types";
import type { ProfilingResults } from "../types/profiler";

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || "http://localhost:8000",
});

export const createMigration = async (data: {
  name: string; customer_co_id: string; description?: string;
  source_adapter_type: string; target_env: string;
  selected_modules?: string[];
}): Promise<Migration> => {
  const res = await api.post("/api/migrations", data);
  return res.data;
};

export const listMigrations = async (): Promise<MigrationSummary[]> => {
  const res = await api.get("/api/migrations");
  return res.data;
};

export const getMigration = async (id: string): Promise<Migration> => {
  const res = await api.get(`/api/migrations/${id}`);
  return res.data;
};

export const deleteMigration = async (id: string): Promise<void> => {
  await api.delete(`/api/migrations/${id}`);
};

export const getMigrationTables = async (migrationId: string): Promise<SourceTableDB[]> => {
  const res = await api.get(`/api/migrations/${migrationId}/tables`);
  return res.data;
};

export const getTableFields = async (migrationId: string, tableId: string): Promise<SourceFieldDB[]> => {
  const res = await api.get(`/api/migrations/${migrationId}/tables/${tableId}/fields`);
  return res.data;
};

export const getAdapterTypes = async (): Promise<AdapterType[]> => {
  const res = await api.get("/api/adapters/types");
  return res.data;
};

export const getERPModules = async (): Promise<ERPModule[]> => {
  const res = await api.get("/api/adapters/erp-modules");
  return res.data;
};

export const uploadCSVFile = async (
  migrationId: string, file: File, module?: string, submodule?: string,
): Promise<CSVUploadResponse> => {
  const formData = new FormData();
  formData.append("file", file);
  const params = new URLSearchParams();
  if (module) params.set("module", module);
  if (submodule) params.set("submodule", submodule);
  const qs = params.toString() ? `?${params.toString()}` : "";
  const res = await api.post(
    `/api/adapters/migrations/${migrationId}/upload-csv${qs}`,
    formData, { headers: { "Content-Type": "multipart/form-data" } }
  );
  return res.data;
};

export const connectAdapter = async (migrationId: string) => {
  const res = await api.post(`/api/adapters/migrations/${migrationId}/connect`);
  return res.data;
};

export const extractSchema = async (migrationId: string): Promise<SchemaExtractionResult> => {
  const res = await api.post(`/api/adapters/migrations/${migrationId}/extract-schema`);
  return res.data;
};

export const runProfiler = async (migrationId: string): Promise<ProfilingRunResult> => {
  const res = await api.post(`/api/profiler/migrations/${migrationId}/run`);
  return res.data;
};

export const getProfilingResults = async (migrationId: string): Promise<ProfilingResults> => {
  const res = await api.get(`/api/profiler/migrations/${migrationId}/results`);
  return res.data;
};

export const confirmSemanticType = async (
  fieldId: string,
  semanticType: string,
): Promise<SourceFieldDB> => {
  const res = await api.put(`/api/profiler/fields/${fieldId}/semantic-confirm`, {
    semantic_type: semanticType,
  });
  return res.data;
};

export const confirmPII = async (
  fieldId: string,
  isPII: boolean,
  piiType: string | null,
): Promise<SourceFieldDB> => {
  const res = await api.put(`/api/profiler/fields/${fieldId}/pii-confirm`, {
    is_pii: isPII,
    pii_type: piiType,
  });
  return res.data;
};

export const confirmFK = async (
  fieldId: string,
  referenceField: string | null,
): Promise<SourceFieldDB> => {
  const res = await api.put(`/api/profiler/fields/${fieldId}/fk-confirm`, {
    fk_reference_field: referenceField,
  });
  return res.data;
};

export const updateTableMapping = async (
  migrationId: string, tableName: string,
  module?: string, submodule?: string, targetTable?: string,
) => {
  await api.put(`/api/adapters/migrations/${migrationId}/tables/${tableName}/module`, {
    module, submodule, target_table: targetTable,
  });
};

export const deleteSourceTable = async (migrationId: string, tableId: string) => {
  const res = await api.delete(`/api/adapters/migrations/${migrationId}/tables/${tableId}`);
  return res.data;
};

export const deleteUploadedFile = async (migrationId: string, filePath: string) => {
  const res = await api.delete(`/api/adapters/migrations/${migrationId}/files`, {
    params: { file_path: filePath },
  });
  return res.data;
};
