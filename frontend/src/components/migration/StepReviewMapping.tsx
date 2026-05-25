import React from "react";
import { useNavigate } from "react-router-dom";
import { useMigrationStore } from "../../stores/migrationStore";
import {
  connectAdapter, extractSchema, getMigrationTables,
  getTableFields, updateTableMapping, deleteSourceTable,
  getERPModules, runProfiler,
} from "../../services/api";
import type { SourceFieldDB, SourceTableDB, ERPModule, D365Submodule } from "../../types";
import {
  Loader2, Database, ChevronDown, ChevronRight, RefreshCw, Trash2, Table2, ShieldCheck,
} from "lucide-react";
import { toast } from "sonner";

function getErrorMessage(error: unknown): string {
  if (error instanceof Error) return error.message;
  const e = error as { response?: { data?: { detail?: string } }; message?: string };
  return e.response?.data?.detail ?? e.message ?? "Unknown error";
}

export const StepReviewMapping: React.FC = () => {
  const navigate = useNavigate();
  const {
    migrationId, dbTables, dbFields, isExtracting,
    setExtracting, setDbData, removeDbTable,
  } = useMigrationStore();

  const [expandedTableId, setExpandedTableId] = React.useState<string | null>(null);
  const [taxonomyModules, setTaxonomyModules] = React.useState<ERPModule[]>([]);
  const [isProfiling, setIsProfiling] = React.useState(false);

  React.useEffect(() => {
    getERPModules().then(setTaxonomyModules).catch(console.error);
  }, []);

  // Flatten submodules from taxonomy for dropdowns
  const filteredSubmodules: Array<{ module: string; submodule: D365Submodule }> = [];
  for (const mod of taxonomyModules) {
    for (const sub of mod.submodules) {
      filteredSubmodules.push({ module: mod.name, submodule: sub });
    }
  }
  const submoduleOptions = filteredSubmodules.map((f) => f.submodule.name);
  const getTablesForSubmodule = (name: string | null | undefined): string[] => {
    if (!name) return [];
    const match = filteredSubmodules.find((f) => f.submodule.name === name);
    return match ? match.submodule.tables : [];
  };
  const getModuleForSubmodule = (name: string | null | undefined): string | null => {
    if (!name) return null;
    const match = filteredSubmodules.find((f) => f.submodule.name === name);
    return match ? match.module : null;
  };

  const handleExtract = async () => {
    if (!migrationId) return;
    setExtracting(true);
    try {
      const connResult = await connectAdapter(migrationId);
      if (!connResult.success) {
        toast.error(`Connection failed: ${connResult.message}`);
        return;
      }
      const extractResult = await extractSchema(migrationId);
      toast.success(`Extracted ${extractResult.tables_processed} table schema(s).`);
      const tables = await getMigrationTables(migrationId);
      const fieldsMap: Record<string, SourceFieldDB[]> = {};
      for (const t of tables) {
        fieldsMap[t.id] = await getTableFields(migrationId, t.id);
      }
      setDbData(tables, fieldsMap);
    } catch (error) {
      toast.error("Schema extraction failed: " + getErrorMessage(error));
    } finally {
      setExtracting(false);
    }
  };

  const refreshTablesAndFields = async () => {
    if (!migrationId) return;
    const tables = await getMigrationTables(migrationId);
    const fieldsMap: Record<string, SourceFieldDB[]> = {};
    for (const t of tables) {
      fieldsMap[t.id] = await getTableFields(migrationId, t.id);
    }
    setDbData(tables, fieldsMap);
  };

  const handleRunProfiler = async () => {
    if (!migrationId) return;
    setIsProfiling(true);
    try {
      const result = await runProfiler(migrationId);
      await refreshTablesAndFields();
      toast.success(
        `Profiled ${result.fields_profiled} fields. Found ${result.pii_fields_detected} PII fields and ${result.fk_suggestions} FK suggestions.`
      );
    } catch (error) {
      toast.error("Profiler failed: " + getErrorMessage(error));
    } finally {
      setIsProfiling(false);
    }
  };

  const handleSubmoduleChange = async (tableId: string, tableName: string, newSubmodule: string) => {
    if (!migrationId) return;
    const parentModule = getModuleForSubmodule(newSubmodule);
    try {
      await updateTableMapping(migrationId, tableName, parentModule || undefined, newSubmodule, undefined);
      useMigrationStore.setState((state) => ({
        dbTables: state.dbTables.map((t) =>
          t.id === tableId
            ? { ...t, module: parentModule || t.module, submodule: newSubmodule, target_table: undefined }
            : t
        ) as SourceTableDB[],
      }));
    } catch {
      toast.error("Failed to update mapping");
    }
  };

  const handleTargetTableChange = async (tableId: string, tableName: string, newTargetTable: string) => {
    if (!migrationId) return;
    try {
      await updateTableMapping(migrationId, tableName, undefined, undefined, newTargetTable);
      useMigrationStore.setState((state) => ({
        dbTables: state.dbTables.map((t) =>
          t.id === tableId ? { ...t, target_table: newTargetTable } : t
        ) as SourceTableDB[],
      }));
    } catch {
      toast.error("Failed to update target table");
    }
  };

  const handleDeleteTable = async (tableId: string, tableName: string) => {
    if (!migrationId) return;
    if (!confirm(`Delete table "${tableName}" and all its fields?`)) return;
    try {
      await deleteSourceTable(migrationId, tableId);
      removeDbTable(tableId);
      toast.success(`Deleted table "${tableName}"`);
    } catch {
      toast.error("Failed to delete table");
    }
  };

  if (isExtracting) {
    return (
      <div className="flex flex-col items-center justify-center py-20">
        <Loader2 className="animate-spin text-blue-500 mb-4" size={48} />
        <h2 className="text-lg font-semibold text-gray-700 mb-1">Discovering Tables...</h2>
        <p className="text-sm text-gray-500">Extracting table structures from your uploaded files.</p>
      </div>
    );
  }

  if (dbTables.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center py-20">
        <Database className="text-gray-300 mb-4" size={56} />
        <h2 className="text-lg font-semibold text-gray-700 mb-1">Ready to Discover Tables</h2>
        <p className="text-sm text-gray-500 mb-6 text-center max-w-md">
          Click below to process your uploaded files and discover table structures, columns, and sample data.
        </p>
        <button onClick={handleExtract} className="btn-primary flex items-center gap-2">
          <Database size={16} /> Discover Tables
        </button>
      </div>
    );
  }

  const totalRows = dbTables.reduce((s, t) => s + t.row_count, 0);
  const totalFields = Object.values(dbFields).reduce((s, f) => s + f.length, 0);

  return (
    <div>
      <div className="flex items-center justify-between mb-4">
        <div>
          <h2 className="text-xl font-semibold text-gray-900">Review Mapping</h2>
          <p className="text-sm text-gray-500">
            {dbTables.length} tables discovered · {totalRows.toLocaleString()} total rows · {totalFields} fields
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={handleRunProfiler}
            disabled={isProfiling}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 border border-blue-200 rounded-lg text-xs font-medium text-blue-700 hover:bg-blue-50 disabled:opacity-60 transition-colors"
          >
            {isProfiling ? <Loader2 className="animate-spin" size={12} /> : <Database size={12} />}
            Run M2 Profile
          </button>
          <button
            onClick={() => migrationId && navigate(`/migrations/${migrationId}/profile-review`)}
            disabled={!migrationId || dbTables.length === 0}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 border border-emerald-200 rounded-lg text-xs font-medium text-emerald-700 hover:bg-emerald-50 disabled:opacity-60 transition-colors"
          >
            <ShieldCheck size={12} />
            Open Profiling Review
          </button>
          <button onClick={handleExtract} className="inline-flex items-center gap-1.5 px-3 py-1.5 border border-gray-300 rounded-lg text-xs font-medium text-gray-600 hover:bg-gray-50 transition-colors">
            <RefreshCw size={12} /> Re-extract
          </button>
        </div>
      </div>

      <div className="border border-gray-200 rounded-xl overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-gray-50">
            <tr>
              <th className="px-4 py-3 text-left w-8"></th>
              <th className="px-4 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wider">Source Table</th>
              <th className="px-4 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wider">Module</th>
              <th className="px-4 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wider">Submodule</th>
              <th className="px-4 py-3 text-right text-xs font-semibold text-gray-500 uppercase tracking-wider">Rows</th>
              <th className="px-4 py-3 text-right text-xs font-semibold text-gray-500 uppercase tracking-wider">Fields</th>
              <th className="px-4 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wider">D365 Target Table</th>
              <th className="px-4 py-3 text-center w-10"></th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-100">
            {dbTables.map((table) => {
              const fields = dbFields[table.id] || [];
              const isExpanded = expandedTableId === table.id;
              const d365Tables = getTablesForSubmodule(table.submodule);

              return (
                <React.Fragment key={table.id}>
                  <tr className="hover:bg-gray-50/50">
                    <td
                      className="px-4 py-3 text-gray-400 cursor-pointer"
                      onClick={() => setExpandedTableId(isExpanded ? null : table.id)}
                    >
                      {isExpanded ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
                    </td>
                    <td className="px-4 py-3">
                      <div>
                        <span className="font-medium text-gray-900 text-xs">
                          {table.display_name || table.name}
                        </span>
                        <span className="text-[10px] text-gray-400 ml-1.5 font-mono">
                          {table.name}
                        </span>
                      </div>
                    </td>
                    <td className="px-4 py-3">
                      <span className="text-xs text-gray-600 bg-gray-100 px-2 py-0.5 rounded font-medium">
                        {table.module || "—"}
                      </span>
                    </td>
                    <td className="px-4 py-3" onClick={(e) => e.stopPropagation()}>
                      <select
                        value={table.submodule || ""}
                        onChange={(e) => handleSubmoduleChange(table.id, table.name, e.target.value)}
                        className="text-[11px] py-1 px-2 w-full max-w-40 border border-gray-200 rounded-md bg-white focus:outline-none focus:ring-1 focus:ring-blue-400"
                      >
                        <option value="">— Select —</option>
                        {submoduleOptions.map((sub) => (
                          <option key={sub} value={sub}>{sub}</option>
                        ))}
                      </select>
                    </td>
                    <td className="px-4 py-3 text-right text-gray-700 text-xs">
                      {table.row_count.toLocaleString()}
                    </td>
                    <td className="px-4 py-3 text-right text-gray-700 text-xs">
                      {fields.length}
                    </td>
                    <td className="px-4 py-3" onClick={(e) => e.stopPropagation()}>
                      <select
                        value={table.target_table || ""}
                        onChange={(e) => handleTargetTableChange(table.id, table.name, e.target.value)}
                        disabled={!table.submodule}
                        className="text-[11px] py-1 px-2 w-full max-w-48 border border-gray-200 rounded-md bg-white focus:outline-none focus:ring-1 focus:ring-blue-400 disabled:bg-gray-50 disabled:text-gray-400"
                      >
                        <option value="">— Select —</option>
                        {d365Tables.map((t) => (
                          <option key={t} value={t}>{t}</option>
                        ))}
                      </select>
                    </td>
                    <td className="px-4 py-3 text-center" onClick={(e) => e.stopPropagation()}>
                      <button
                        onClick={() => handleDeleteTable(table.id, table.name)}
                        className="p-1 text-gray-300 hover:text-red-500 transition-colors"
                        title="Delete this table"
                      >
                        <Trash2 size={14} />
                      </button>
                    </td>
                  </tr>

                  {isExpanded && (
                    <tr>
                      <td colSpan={8} className="bg-gray-50 px-6 py-4">
                        <div className="flex items-center gap-2 mb-3">
                          <Table2 size={14} className="text-blue-500" />
                          <span className="text-xs font-semibold text-gray-700">
                            Column Details ({fields.length} fields)
                          </span>
                          {table.target_table && (
                            <span className="text-[10px] bg-green-50 text-green-700 border border-green-200 px-2 py-0.5 rounded font-medium">
                              Maps to: {table.target_table}
                            </span>
                          )}
                        </div>
                        <div className="bg-white rounded-lg border overflow-hidden">
                          <table className="w-full text-xs">
                            <thead className="bg-gray-100">
                              <tr>
                                <th className="px-3 py-2 text-left">Column Name</th>
                                <th className="px-3 py-2 text-left">Type</th>
                                <th className="px-3 py-2 text-left">Semantic</th>
                                <th className="px-3 py-2 text-left">PII</th>
                                <th className="px-3 py-2 text-left">FK Hint</th>
                                <th className="px-3 py-2 text-left">Sample Values</th>
                              </tr>
                            </thead>
                            <tbody className="divide-y divide-gray-50">
                              {fields.map((field) => {
                                let sampleVals: string[] = [];
                                try {
                                  sampleVals = field.sample_values ? JSON.parse(field.sample_values) : [];
                                } catch { /* ignore */ }
                                return (
                                  <tr key={field.id} className="hover:bg-gray-50">
                                    <td className="px-3 py-2 font-mono font-medium text-gray-900">{field.name}</td>
                                    <td className="px-3 py-2">
                                      <span className="bg-blue-50 text-blue-700 px-2 py-0.5 rounded text-[10px] font-semibold">
                                        {field.inferred_type}
                                      </span>
                                    </td>
                                    <td className="px-3 py-2">
                                      {field.semantic_type ? (
                                        <span className="bg-violet-50 text-violet-700 px-2 py-0.5 rounded text-[10px] font-semibold">
                                          {field.semantic_type}
                                          {field.semantic_confidence ? ` ${(field.semantic_confidence * 100).toFixed(0)}%` : ""}
                                        </span>
                                      ) : (
                                        <span className="text-gray-300">-</span>
                                      )}
                                    </td>
                                    <td className="px-3 py-2">
                                      {field.is_pii ? (
                                        <span className="bg-red-50 text-red-700 px-2 py-0.5 rounded text-[10px] font-semibold">
                                          {field.pii_type || "PII"}
                                        </span>
                                      ) : (
                                        <span className="text-gray-300">-</span>
                                      )}
                                    </td>
                                    <td className="px-3 py-2">
                                      {field.is_foreign_key_hint ? (
                                        <span className="bg-amber-50 text-amber-700 px-2 py-0.5 rounded text-[10px] font-semibold">
                                          {field.fk_reference_table}.{field.fk_reference_field}
                                        </span>
                                      ) : (
                                        <span className="text-gray-300">-</span>
                                      )}
                                    </td>
                                    <td className="px-3 py-2 text-gray-500 truncate max-w-60">
                                      {sampleVals.slice(0, 3).join(", ")}{sampleVals.length > 3 ? "…" : ""}
                                    </td>
                                  </tr>
                                );
                              })}
                            </tbody>
                          </table>
                        </div>
                      </td>
                    </tr>
                  )}
                </React.Fragment>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
};
