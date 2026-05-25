import { create } from "zustand";
import type { CSVUploadResponse, SourceTableDB, SourceFieldDB, ERPModule, Migration } from "../types";

const MAX_FILES_PER_SUBMODULE = 5;

interface WizardState {
  // ── Wizard navigation ──
  currentStep: number;
  // ── Step 1: Select Source ──
  source_adapter_type: string;
  // ── Step 2: Upload Files ──
  erpModules: ERPModule[];
  /** Files attached per submodule: key = "ModuleName::SubmoduleName" */
  submoduleFiles: Record<string, CSVUploadResponse[]>;
  isUploading: boolean;
  /** Which submodule's file picker is currently open */
  activeSubmoduleKey: string | null;
  // ── Step 3: Review Mapping ──
  dbTables: SourceTableDB[];
  dbFields: Record<string, SourceFieldDB[]>;
  isExtracting: boolean;
  // ── Shared ──
  migrationId: string | null;
  // Legacy fields kept for API compat
  name: string;
  customer_co_id: string;
  description: string;
  target_env: string;
  selectedModules: string[];
  uploadedFiles: CSVUploadResponse[];

  // ── Actions ──
  nextStep: () => void;
  prevStep: () => void;
  setStep: (s: number) => void;
  setSourceType: (t: string) => void;
  setERPModules: (m: ERPModule[]) => void;
  addSubmoduleFile: (key: string, file: CSVUploadResponse) => void;
  removeSubmoduleFile: (key: string, filePath: string) => void;
  setUploading: (v: boolean) => void;
  setActiveSubmoduleKey: (k: string | null) => void;
  setDbData: (tables: SourceTableDB[], fields: Record<string, SourceFieldDB[]>) => void;
  setExtracting: (v: boolean) => void;
  setMigrationId: (id: string) => void;
  removeDbTable: (tableId: string) => void;
  hydrateMigration: (migration: Migration, tables: SourceTableDB[], fields: Record<string, SourceFieldDB[]>) => void;
  reset: () => void;
  // Legacy actions kept for compat
  setBasicInfo: (d: { name: string; customer_co_id: string; description: string; target_env: string }) => void;
  setSelectedModules: (m: string[]) => void;
  addUploadedFile: (f: CSVUploadResponse) => void;
  removeUploadedFile: (filePath: string) => void;
}

const initial = {
  currentStep: 0,
  source_adapter_type: "",
  erpModules: [],
  submoduleFiles: {} as Record<string, CSVUploadResponse[]>,
  isUploading: false,
  activeSubmoduleKey: null,
  dbTables: [],
  dbFields: {},
  isExtracting: false,
  migrationId: null,
  // Legacy
  name: "",
  customer_co_id: "",
  description: "",
  target_env: "UAT Sandbox",
  selectedModules: [],
  uploadedFiles: [],
};

export const useMigrationStore = create<WizardState>((set) => ({
  ...initial,

  nextStep: () => set((s) => ({ currentStep: Math.min(s.currentStep + 1, 2) })),
  prevStep: () => set((s) => ({ currentStep: Math.max(s.currentStep - 1, 0) })),
  setStep: (step) => set({ currentStep: step }),

  setSourceType: (t) => set({ source_adapter_type: t }),
  setERPModules: (m) => set({ erpModules: m }),

  addSubmoduleFile: (key, file) =>
    set((s) => {
      const existing = s.submoduleFiles[key] || [];
      if (existing.length >= MAX_FILES_PER_SUBMODULE) return s;
      return { submoduleFiles: { ...s.submoduleFiles, [key]: [...existing, file] } };
    }),

  removeSubmoduleFile: (key, filePath) =>
    set((s) => ({
      submoduleFiles: {
        ...s.submoduleFiles,
        [key]: (s.submoduleFiles[key] || []).filter((f) => f.file_path !== filePath),
      },
    })),

  setUploading: (v) => set({ isUploading: v }),
  setActiveSubmoduleKey: (k) => set({ activeSubmoduleKey: k }),

  setDbData: (tables, fields) => set({ dbTables: tables, dbFields: fields }),
  setExtracting: (v) => set({ isExtracting: v }),
  setMigrationId: (id) => set({ migrationId: id }),

  removeDbTable: (tableId) =>
    set((s) => {
      const newFields = { ...s.dbFields };
      delete newFields[tableId];
      return {
        dbTables: s.dbTables.filter((t) => t.id !== tableId),
        dbFields: newFields,
      };
    }),

  hydrateMigration: (migration, tables, fields) => {
    const targetStep = tables.length > 0 ? 2 : 1;
    set({
      currentStep: targetStep,
      migrationId: migration.id,
      name: migration.name,
      customer_co_id: migration.customer_co_id,
      description: migration.description || "",
      target_env: migration.target_env,
      source_adapter_type: migration.source_adapter_type,
      dbTables: tables,
      dbFields: fields,
      isUploading: false,
      isExtracting: false,
    });
  },

  reset: () => set(initial),

  // Legacy actions
  setBasicInfo: (d) => set(d),
  setSelectedModules: (m) => set({ selectedModules: m }),
  addUploadedFile: (f) => set((s) => ({ uploadedFiles: [...s.uploadedFiles, f] })),
  removeUploadedFile: (filePath) =>
    set((s) => ({
      uploadedFiles: s.uploadedFiles.filter((f) => f.file_path !== filePath),
    })),
}));