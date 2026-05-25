import React, { useEffect, useRef } from "react";
import { useMigrationStore } from "../../stores/migrationStore";
import { uploadCSVFile, deleteUploadedFile, getERPModules } from "../../services/api";
import type { CSVUploadResponse } from "../../types";
import {
  Upload, FileText, FileSpreadsheet, X, Paperclip, Loader2, AlertTriangle,
} from "lucide-react";
import { toast } from "sonner";
import axios from "axios";

const MAX_FILES_PER_SUBMODULE = 5;

const FileIcon: React.FC<{ filename: string }> = ({ filename }) => {
  const ext = filename.split(".").pop()?.toLowerCase();
  if (ext && ["xlsx", "xls", "xlsm"].includes(ext)) {
    return <FileSpreadsheet size={13} className="text-emerald-600" />;
  }
  return <FileText size={13} className="text-blue-500" />;
};

const formatSize = (bytes: number) => {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1_048_576) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / 1_048_576).toFixed(1)} MB`;
};

/**
 * Extract a user-friendly error message from an axios error.
 * Handles HTTP 409 (duplicate file) specifically.
 */
function getUploadError(error: unknown, filename: string): string {
  if (axios.isAxiosError(error)) {
    const status = error.response?.status;
    const detail = error.response?.data?.detail;
    if (status === 409) {
      return detail || `Duplicate: "${filename}" has already been uploaded.`;
    }
    return detail || error.message || "Upload failed";
  }
  if (error instanceof Error) return error.message;
  return "Upload failed";
}

export const StepUploadFiles: React.FC = () => {
  const {
    migrationId, erpModules, setERPModules,
    submoduleFiles, addSubmoduleFile, removeSubmoduleFile,
    isUploading, setUploading, activeSubmoduleKey, setActiveSubmoduleKey,
  } = useMigrationStore();

  const fileInputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (erpModules.length === 0) {
      getERPModules().then(setERPModules).catch(console.error);
    }
  }, [erpModules.length, setERPModules]);

  // Build a flat list of submodules with their parent module
  const flatSubmodules: Array<{ module: string; submodule: string; key: string }> = [];
  for (const mod of erpModules) {
    for (const sub of mod.submodules) {
      const key = `${mod.name}::${sub.name}`;
      flatSubmodules.push({ module: mod.name, submodule: sub.name, key });
    }
  }

  const handleAttachClick = (key: string) => {
    setActiveSubmoduleKey(key);
    setTimeout(() => {
      fileInputRef.current?.click();
    }, 50);
  };

  const handleFileChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const files = e.target.files;
    if (!files || !files.length || !migrationId || !activeSubmoduleKey) return;

    const [moduleName, submoduleName] = activeSubmoduleKey.split("::");
    const currentFiles = submoduleFiles[activeSubmoduleKey] || [];

    const remaining = MAX_FILES_PER_SUBMODULE - currentFiles.length;
    if (remaining <= 0) {
      toast.error(`Maximum ${MAX_FILES_PER_SUBMODULE} files per table already reached`);
      return;
    }

    const filesToUpload = Array.from(files).slice(0, remaining);
    setUploading(true);

    for (const file of filesToUpload) {
      try {
        const result = await uploadCSVFile(migrationId, file, moduleName, submoduleName);
        addSubmoduleFile(activeSubmoduleKey, result);

        if (result.detected_adapter_type === "excel") {
          toast.success(`${file.name} — Excel, ${result.sheet_count} sheet(s), ${result.row_count.toLocaleString()} rows`);
        } else if (result.detected_adapter_type === "csv_multi") {
          toast.success(`${file.name} — Multi-table CSV (${result.discriminator_column}), ${result.row_count.toLocaleString()} rows`);
        } else {
          toast.success(`${file.name} — ${result.row_count.toLocaleString()} rows, ${result.column_count} columns`);
        }
      } catch (error) {
        const msg = getUploadError(error, file.name);

        // HTTP 409 = duplicate file — show a special warning toast
        if (axios.isAxiosError(error) && error.response?.status === 409) {
          toast.error(`Duplicate file: ${msg}`, {
            duration: 6000,
            icon: <AlertTriangle size={16} className="text-amber-500" />,
          });
        } else {
          toast.error(`Failed to upload ${file.name}: ${msg}`);
        }
      }
    }

    setUploading(false);
    setActiveSubmoduleKey(null);
    if (fileInputRef.current) fileInputRef.current.value = "";
  };

  const handleRemoveFile = async (key: string, file: CSVUploadResponse) => {
    if (!migrationId) return;
    try {
      await deleteUploadedFile(migrationId, file.file_path);
      removeSubmoduleFile(key, file.file_path);
      toast.success(`Removed ${file.filename}`);
    } catch (error) {
      const err = error as { response?: { data?: { detail?: string } }; message?: string };
      toast.error("Failed to remove file: " + (err.response?.data?.detail ?? err.message ?? "Unknown error"));
    }
  };

  // Group submodules by module for display
  const moduleGroups: Record<string, Array<{ submodule: string; key: string }>> = {};
  for (const item of flatSubmodules) {
    if (!moduleGroups[item.module]) moduleGroups[item.module] = [];
    moduleGroups[item.module].push({ submodule: item.submodule, key: item.key });
  }

  const totalAttached = Object.values(submoduleFiles).reduce(
    (sum, files) => sum + files.length, 0
  );

  return (
    <div>
      <h2 className="text-xl font-semibold text-gray-900 mb-1">Upload Files for Tables</h2>
      <p className="text-sm text-gray-500 mb-6">
        Upload CSV or Excel files for each table. Max {MAX_FILES_PER_SUBMODULE} files per table.
        Duplicate files (same content) are automatically blocked.
      </p>

      {/* Hidden file input */}
      <input
        ref={fileInputRef}
        type="file"
        accept=".csv,.tsv,.txt,.xlsx,.xls,.xlsm"
        multiple
        onChange={handleFileChange}
        className="hidden"
      />

      {/* Summary bar */}
      {totalAttached > 0 && (
        <div className="mb-4 px-4 py-2.5 bg-blue-50 border border-blue-200 rounded-lg text-xs text-blue-800 font-medium flex items-center gap-2">
          <Paperclip size={14} />
          {totalAttached} file{totalAttached !== 1 ? "s" : ""} attached across{" "}
          {Object.keys(submoduleFiles).filter((k) => submoduleFiles[k].length > 0).length} table
          {Object.keys(submoduleFiles).filter((k) => submoduleFiles[k].length > 0).length !== 1 ? "s" : ""}
        </div>
      )}

      {/* Table of submodules */}
      <div className="border border-gray-200 rounded-xl overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-gray-50">
            <tr>
              <th className="px-5 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wider">Table Name</th>
              <th className="px-5 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wider">File Name</th>
              <th className="px-5 py-3 text-center text-xs font-semibold text-gray-500 uppercase tracking-wider w-36">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-100">
            {Object.entries(moduleGroups).map(([moduleName, subs]) => (
              <React.Fragment key={moduleName}>
                <tr className="bg-gray-50/50">
                  <td colSpan={3} className="px-5 py-2 text-xs font-bold text-gray-500 uppercase tracking-wider">
                    {moduleName}
                  </td>
                </tr>
                {subs.map(({ submodule, key }) => {
                  const files = submoduleFiles[key] || [];
                  const isFull = files.length >= MAX_FILES_PER_SUBMODULE;

                  return (
                    <tr key={key} className="hover:bg-gray-50/50">
                      <td className="px-5 py-3">
                        <span className="font-medium text-gray-900">{submodule}</span>
                      </td>
                      <td className="px-5 py-3">
                        {files.length === 0 ? (
                          <span className="text-gray-400 text-xs italic">No file attached</span>
                        ) : (
                          <div className="flex flex-col gap-1">
                            {files.map((f) => (
                              <div key={f.file_path} className="flex items-center gap-1.5 text-xs">
                                <FileIcon filename={f.filename} />
                                <span className="text-gray-700 font-medium">{f.filename}</span>
                                <span className="text-gray-400">
                                  ({f.row_count.toLocaleString()} rows · {formatSize(f.file_size_bytes)})
                                </span>
                                {f.detected_adapter_type === "excel" && (
                                  <span className="text-[10px] bg-green-50 text-green-700 border border-green-200 px-1.5 py-0.5 rounded font-medium">
                                    {f.sheet_count} sheet{f.sheet_count !== 1 ? "s" : ""}
                                  </span>
                                )}
                                {f.detected_adapter_type === "csv_multi" && (
                                  <span className="text-[10px] bg-purple-50 text-purple-700 border border-purple-200 px-1.5 py-0.5 rounded font-medium">
                                    Multi-table
                                  </span>
                                )}
                                <button
                                  onClick={() => handleRemoveFile(key, f)}
                                  className="p-0.5 text-gray-300 hover:text-red-500 transition-colors"
                                  title="Remove file"
                                >
                                  <X size={12} />
                                </button>
                              </div>
                            ))}
                          </div>
                        )}
                      </td>
                      <td className="px-5 py-3 text-center">
                        <button
                          onClick={() => handleAttachClick(key)}
                          disabled={isUploading || isFull}
                          className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium transition-colors ${
                            isFull
                              ? "bg-gray-100 text-gray-400 cursor-not-allowed"
                              : "bg-blue-50 text-blue-700 hover:bg-blue-100 border border-blue-200"
                          }`}
                        >
                          {isUploading && activeSubmoduleKey === key ? (
                            <>
                              <Loader2 size={12} className="animate-spin" /> Uploading…
                            </>
                          ) : (
                            <>
                              <Upload size={12} /> Attach File
                            </>
                          )}
                        </button>
                        {files.length > 0 && (
                          <span className="block text-[10px] text-gray-400 mt-1">
                            {files.length}/{MAX_FILES_PER_SUBMODULE}
                          </span>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </React.Fragment>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};