import React from "react";
import { useMigrationStore } from "../../stores/migrationStore";
import { SOURCE_ERP_OPTIONS } from "../../types";

export const StepSelectSource: React.FC = () => {
  const { source_adapter_type, setSourceType } = useMigrationStore();

  return (
    <div>
      <h2 className="text-xl font-semibold text-gray-900 mb-1">Select Source</h2>
      <p className="text-sm text-gray-500 mb-8">Choose the source ERP system</p>

      <div className="max-w-sm">
        <label className="block text-xs font-semibold text-gray-500 uppercase tracking-wider mb-2">
          Choose Your Source ERP
        </label>
        <select
          value={source_adapter_type}
          onChange={(e) => setSourceType(e.target.value)}
          className="w-full px-4 py-3 border border-gray-300 rounded-lg text-sm text-gray-900 bg-white focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500 appearance-none cursor-pointer"
        >
          <option value="">— Select ERP system —</option>
          {SOURCE_ERP_OPTIONS.map((opt) => (
            <option key={opt.value} value={opt.value}>
              {opt.label}
              {!opt.ready ? " (Coming Soon)" : ""}
            </option>
          ))}
        </select>
        {source_adapter_type && !SOURCE_ERP_OPTIONS.find((o) => o.value === source_adapter_type)?.ready && (
          <p className="mt-2 text-xs text-amber-600 font-medium">
            This source type is not yet available. Only CSV is currently supported.
          </p>
        )}
      </div>
    </div>
  );
};