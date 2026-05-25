import { useEffect, useMemo, useState } from "react";
import { Link, useParams } from "react-router-dom";
import {
  AlertTriangle,
  ArrowLeft,
  CheckCircle2,
  Database,
  KeyRound,
  Loader2,
  Shield,
  Sparkles,
} from "lucide-react";
import { toast } from "sonner";

import {
  confirmFK,
  confirmPII,
  confirmSemanticType,
  getProfilingResults,
} from "../services/api";
import type { ProfiledTable } from "../types/profiler";

const SEMANTIC_OPTIONS = [
  "Text",
  "Email",
  "Phone",
  "CurrencyAmount",
  "CurrencyCode",
  "BooleanFlag",
  "Date",
  "VendorAccount",
  "CustomerAccount",
  "LedgerAccount",
  "InvoiceNumber",
  "GSTIN",
  "PAN",
  "Aadhaar",
  "Address",
  "Name",
  "Identifier",
];

const PII_OPTIONS = [
  "email",
  "phone",
  "aadhaar",
  "pan",
  "tax_id",
  "bank_account",
  "credit_card",
  "address",
  "date_of_birth",
  "passport",
  "salary",
  "national_id",
];

function confidenceLabel(value?: number | null) {
  return `${Math.round((value || 0) * 100)}%`;
}

function confidenceColor(value?: number | null) {
  if ((value || 0) >= 0.85) return "bg-emerald-500";
  if ((value || 0) >= 0.65) return "bg-amber-500";
  return "bg-red-500";
}

export default function ProfilingReviewPage() {
  const { id } = useParams();
  const [tables, setTables] = useState<ProfiledTable[]>([]);
  const [loading, setLoading] = useState(true);
  const [savingFieldId, setSavingFieldId] = useState<string | null>(null);
  const [filter, setFilter] = useState<"all" | "pii" | "conflicts" | "lowConfidence" | "unreviewed">("all");

  const stats = useMemo(() => {
    const fields = tables.flatMap((table) => table.fields);
    return {
      fields: fields.length,
      conflicts: fields.filter((field) => field.conflict).length,
      pii: fields.filter((field) => field.is_pii).length,
      fk: fields.filter((field) => field.fk_reference_field).length,
      confirmed: fields.filter(
        (field) => field.semantic_confirmed || field.pii_confirmed || field.fk_confirmed,
      ).length,
    };
  }, [tables]);

  const visibleTables = useMemo(() => {
    return tables
      .map((table) => ({
        ...table,
        fields: table.fields.filter((field) => {
          if (filter === "pii") return field.is_pii;
          if (filter === "conflicts") return field.conflict;
          if (filter === "lowConfidence") return (field.semantic_confidence || 0) < 0.75;
          if (filter === "unreviewed") return field.review_status !== "approved";
          return true;
        }),
      }))
      .filter((table) => table.fields.length > 0);
  }, [tables, filter]);

  const loadData = async () => {
    if (!id) return;
    try {
      const data = await getProfilingResults(id);
      setTables(data.tables);
    } catch (error) {
      toast.error("Could not load profiling results");
      console.error(error);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [id]);

  const withSave = async (fieldId: string, action: () => Promise<unknown>) => {
    setSavingFieldId(fieldId);
    try {
      await action();
      await loadData();
      toast.success("Review saved");
    } catch (error) {
      toast.error("Could not save review");
      console.error(error);
    } finally {
      setSavingFieldId(null);
    }
  };

  if (loading) {
    return (
      <div className="flex h-screen items-center justify-center bg-gray-50">
        <div className="flex items-center gap-3 text-sm font-medium text-gray-600">
          <Loader2 className="animate-spin text-blue-600" size={18} />
          Loading profiling results
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <div className="border-b border-gray-200 bg-white">
        <div className="mx-auto max-w-7xl px-6 py-5">
          <div className="mb-4 flex items-center justify-between gap-4">
            <Link
              to={id ? `/migrations/resume/${id}` : "/"}
              className="inline-flex items-center gap-2 text-sm font-medium text-gray-600 hover:text-gray-900"
            >
              <ArrowLeft size={16} />
              Back to migration
            </Link>
            <div className="inline-flex items-center gap-2 rounded-md border border-blue-200 bg-blue-50 px-3 py-1.5 text-xs font-semibold text-blue-700">
              <Sparkles size={14} />
              AI suggestions require human validation
            </div>
          </div>

          <div className="flex flex-col gap-5 lg:flex-row lg:items-end lg:justify-between">
            <div>
              <h1 className="text-2xl font-semibold text-gray-950">Metadata Profiling Review</h1>
              <p className="mt-1 max-w-2xl text-sm text-gray-500">
                Review semantic mappings, PII flags, and FK suggestions before the metadata moves forward.
              </p>
            </div>

            <div className="grid grid-cols-5 gap-2 text-center">
              {[
                ["Fields", stats.fields],
                ["Conflicts", stats.conflicts],
                ["PII", stats.pii],
                ["FK", stats.fk],
                ["Confirmed", stats.confirmed],
              ].map(([label, value]) => (
                <div key={label} className="min-w-20 rounded-md border border-gray-200 bg-white px-3 py-2">
                  <div className="text-base font-semibold text-gray-950">{value}</div>
                  <div className="text-[10px] font-medium uppercase text-gray-400">{label}</div>
                </div>
              ))}
            </div>
          </div>

          <div className="mt-5 flex flex-wrap gap-2">
            {[
              ["all", "All fields"],
              ["pii", "PII only"],
              ["conflicts", "Conflicts"],
              ["lowConfidence", "Low confidence"],
              ["unreviewed", "Unreviewed"],
            ].map(([value, label]) => (
              <button
                key={value}
                onClick={() => setFilter(value as typeof filter)}
                className={`rounded-md border px-3 py-1.5 text-xs font-semibold ${
                  filter === value
                    ? "border-blue-500 bg-blue-50 text-blue-700"
                    : "border-gray-200 bg-white text-gray-600 hover:bg-gray-50"
                }`}
              >
                {label}
              </button>
            ))}
          </div>
        </div>
      </div>

      <div className="mx-auto max-w-7xl space-y-5 px-6 py-6">
        {tables.length === 0 ? (
          <div className="flex min-h-80 flex-col items-center justify-center rounded-md border border-dashed border-gray-300 bg-white">
            <Database className="mb-3 text-gray-300" size={44} />
            <h2 className="text-base font-semibold text-gray-800">No profiling results yet</h2>
            <p className="mt-1 text-sm text-gray-500">Run M2 Profile from the mapping review screen first.</p>
          </div>
        ) : (
          visibleTables.map((table) => (
            <section key={table.table_id} className="overflow-hidden rounded-md border border-gray-200 bg-white">
              <div className="flex items-center justify-between border-b border-gray-200 bg-gray-100 px-4 py-3">
                <div>
                  <h2 className="text-sm font-semibold text-gray-950">
                    {table.display_name || table.table_name}
                  </h2>
                  <p className="font-mono text-[11px] text-gray-500">{table.table_name}</p>
                </div>
                <div className="text-xs font-medium text-gray-500">{table.fields.length} fields</div>
              </div>

              <div className="overflow-x-auto">
                <table className="min-w-full text-sm">
                  <thead className="border-b border-gray-200 bg-gray-50">
                    <tr>
                      <th className="px-4 py-3 text-left text-xs font-semibold text-gray-500">Field</th>
                      <th className="px-4 py-3 text-left text-xs font-semibold text-gray-500">Inferred</th>
                      <th className="px-4 py-3 text-left text-xs font-semibold text-gray-500">Semantic Type</th>
                      <th className="px-4 py-3 text-left text-xs font-semibold text-gray-500">Confidence</th>
                      <th className="px-4 py-3 text-left text-xs font-semibold text-gray-500">PII</th>
                      <th className="px-4 py-3 text-left text-xs font-semibold text-gray-500">FK</th>
                      <th className="px-4 py-3 text-left text-xs font-semibold text-gray-500">Samples</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-gray-100">
                    {table.fields.map((field) => {
                      const saving = savingFieldId === field.id;
                      return (
                        <tr key={field.id} className={field.conflict ? "bg-red-50" : "bg-white"}>
                          <td className="px-4 py-3 align-top">
                            <div className="font-medium text-gray-950">{field.name}</div>
                            <div className="mt-1 flex flex-wrap gap-1">
                              {field.conflict && (
                                <span className="inline-flex items-center gap-1 rounded bg-red-100 px-1.5 py-0.5 text-[10px] font-semibold text-red-700">
                                  <AlertTriangle size={11} />
                                  Conflict
                                </span>
                              )}
                              {field.semantic_confirmed && (
                                <span className="inline-flex items-center gap-1 rounded bg-emerald-50 px-1.5 py-0.5 text-[10px] font-semibold text-emerald-700">
                                  <CheckCircle2 size={11} />
                                  Semantic confirmed
                                </span>
                              )}
                            </div>
                          </td>

                          <td className="px-4 py-3 align-top">
                            <span className="rounded bg-blue-50 px-2 py-1 text-xs font-semibold text-blue-700">
                              {field.inferred_type}
                            </span>
                          </td>

                          <td className="px-4 py-3 align-top">
                            <select
                              value={field.semantic_type || "Text"}
                              disabled={saving}
                              onChange={(event) =>
                                withSave(field.id, () => confirmSemanticType(field.id, event.target.value))
                              }
                              className="w-44 rounded-md border border-gray-300 bg-white px-2 py-1.5 text-xs focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500"
                            >
                              {SEMANTIC_OPTIONS.map((option) => (
                                <option key={option} value={option}>
                                  {option}
                                </option>
                              ))}
                            </select>
                            {!!field.candidate_types?.length && (
                              <div className="mt-1 text-[10px] text-gray-400">
                                Candidates: {field.candidate_types.slice(0, 3).join(", ")}
                              </div>
                            )}
                            {field.semantic_reason && (
                              <div className="mt-1 max-w-52 text-[10px] text-gray-500">
                                {field.semantic_reason}
                              </div>
                            )}
                            {field.llm_model_used && (
                              <div className="mt-1 text-[10px] font-semibold text-violet-700">
                                LLM: {field.llm_model_used}
                              </div>
                            )}
                          </td>

                          <td className="px-4 py-3 align-top">
                            <div className="flex items-center gap-2">
                              <div className="h-2 w-24 overflow-hidden rounded-full bg-gray-200">
                                <div
                                  className={`h-2 rounded-full ${confidenceColor(field.semantic_confidence)}`}
                                  style={{ width: confidenceLabel(field.semantic_confidence) }}
                                />
                              </div>
                              <span className="w-9 text-xs font-semibold text-gray-700">
                                {confidenceLabel(field.semantic_confidence)}
                              </span>
                            </div>
                          </td>

                          <td className="px-4 py-3 align-top">
                            <div className="space-y-2">
                              <label className="flex items-center gap-2 text-xs font-medium text-gray-700">
                                <input
                                  type="checkbox"
                                  checked={field.is_pii || false}
                                  disabled={saving}
                                  onChange={(event) =>
                                    withSave(field.id, () =>
                                      confirmPII(field.id, event.target.checked, field.pii_type || null),
                                    )
                                  }
                                  className="h-4 w-4 rounded border-gray-300"
                                />
                                <Shield size={13} className={field.is_pii ? "text-red-600" : "text-gray-400"} />
                                {field.is_pii ? "PII" : "Not PII"}
                              </label>
                              {field.is_pii && (
                                <select
                                  value={field.pii_type || ""}
                                  disabled={saving}
                                  onChange={(event) =>
                                    withSave(field.id, () => confirmPII(field.id, true, event.target.value || null))
                                  }
                                  className="w-36 rounded-md border border-gray-300 bg-white px-2 py-1 text-xs"
                                >
                                  <option value="">Select type</option>
                                  {PII_OPTIONS.map((option) => (
                                    <option key={option} value={option}>
                                      {option}
                                    </option>
                                  ))}
                                </select>
                              )}
                              {field.pii_confirmed && (
                                <div className="text-[10px] font-semibold text-emerald-700">PII confirmed</div>
                              )}
                              {field.pii_reason && (
                                <div className="max-w-40 text-[10px] text-gray-500">{field.pii_reason}</div>
                              )}
                            </div>
                          </td>

                          <td className="px-4 py-3 align-top">
                            <div className="space-y-2">
                              <div className="flex items-center gap-1 text-xs text-gray-700">
                                <KeyRound size={13} className="text-amber-600" />
                                <span className="max-w-44 truncate">{field.fk_reference_field || "-"}</span>
                              </div>
                              {!!field.fk_confidence && (
                                <div className="text-[10px] text-gray-500">
                                  Confidence: {confidenceLabel(field.fk_confidence)}
                                </div>
                              )}
                              {field.fk_reference_field && !field.fk_confirmed && (
                                <button
                                  disabled={saving}
                                  onClick={() => withSave(field.id, () => confirmFK(field.id, field.fk_reference_field || null))}
                                  className="rounded-md border border-amber-200 bg-amber-50 px-2 py-1 text-[10px] font-semibold text-amber-700 hover:bg-amber-100 disabled:opacity-60"
                                >
                                  Confirm FK
                                </button>
                              )}
                              {field.fk_confirmed && (
                                <div className="text-[10px] font-semibold text-emerald-700">FK confirmed</div>
                              )}
                            </div>
                          </td>

                          <td className="max-w-72 px-4 py-3 align-top">
                            <div className="space-y-1 text-xs text-gray-600">
                              {field.sample_values?.slice(0, 3).map((sample, index) => (
                                <div key={`${field.id}-${index}`} className="truncate font-mono">
                                  {sample}
                                </div>
                              ))}
                            </div>
                            {saving && (
                              <div className="mt-2 flex items-center gap-1 text-[10px] font-medium text-blue-600">
                                <Loader2 className="animate-spin" size={10} />
                                Saving
                              </div>
                            )}
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </section>
          ))
        )}
      </div>
    </div>
  );
}
