import React, { useEffect } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { useMigrationStore } from "../../stores/migrationStore";
import { createMigration, getMigration, getMigrationTables, getTableFields } from "../../services/api";
import { StepSelectSource } from "./StepSelectSource";
import { StepUploadFiles } from "./StepUploadFiles";
import { StepReviewMapping } from "./StepReviewMapping";
import { toast } from "sonner";
import { ArrowRight, Check, Database, Upload, RefreshCw } from "lucide-react";
import type { SourceFieldDB } from "../../types";

const STEPS = [
  { label: "Select Source", desc: "Choose the source ERP system", icon: Database },
  { label: "Upload Files for Tables", desc: "Attach CSV/Excel files to tables", icon: Upload },
  { label: "Review Mapping", desc: "Verify discovered tables & mapping", icon: RefreshCw },
];

export const MigrationWizard: React.FC<{ isResuming?: boolean }> = ({ isResuming = false }) => {
  const navigate = useNavigate();
  const { id: resumeId } = useParams();

  const store = useMigrationStore();
  const {
    currentStep, nextStep, prevStep,
    migrationId, source_adapter_type, setMigrationId, reset, hydrateMigration,
  } = store;

  useEffect(() => {
    if (isResuming && resumeId) {
      const loadExisting = async () => {
        try {
          const migration = await getMigration(resumeId);
          const tables = await getMigrationTables(resumeId);
          const fieldsMap: Record<string, SourceFieldDB[]> = {};
          for (const t of tables) {
            fieldsMap[t.id] = await getTableFields(resumeId, t.id);
          }
          hydrateMigration(migration, tables, fieldsMap);
        } catch (error) {
          console.error("Failed to resume migration", error);
          reset();
        }
      };
      loadExisting();
    } else {
      reset();
    }
  }, [isResuming, resumeId, reset, hydrateMigration]);

  const handleNext = async () => {
    if (currentStep === 0 && !migrationId) {
      if (!source_adapter_type) {
        toast.error("Please select a source ERP system");
        return;
      }
      if (source_adapter_type !== "csv") {
        toast.error("Only CSV source is currently available. Other sources are coming soon.");
        return;
      }
      try {
        const timestamp = new Date().toLocaleString().replace(/[/:]/g, "-");
        const migration = await createMigration({
          name: `Migration ${timestamp}`,
          customer_co_id: "DEFAULT",
          description: "",
          source_adapter_type,
          target_env: "UAT Sandbox",
          selected_modules: [],
        });
        setMigrationId(migration.id);
        toast.success("Migration created");
      } catch (e) {
        const err = e as { response?: { data?: { detail?: string } }; message?: string };
        toast.error("Failed to create migration: " + (err.response?.data?.detail ?? err.message ?? "Unknown error"));
        return;
      }
    }

    if (currentStep === 1) {
      const totalFiles = Object.values(store.submoduleFiles).reduce((s, f) => s + f.length, 0);
      if (totalFiles === 0) {
        toast.error("Please attach at least one file before proceeding");
        return;
      }
    }

    nextStep();
  };

  const handleConfirm = () => {
    toast.success("Source onboarding complete! Data is ready for the M2 Profiler Agent.");
    navigate("/");
  };

  const handleReset = () => {
    if (currentStep === 0) {
      store.reset();
    } else {
      prevStep();
    }
  };

  return (
    <div className="flex h-screen bg-gray-50">
      {/* ── Left: Step Navigation ── */}
      <div className="w-72 bg-white border-r border-gray-200 flex flex-col">
        <div className="p-6 border-b border-gray-100">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 bg-blue-600 rounded-lg flex items-center justify-center">
              <Database size={16} className="text-white" />
            </div>
            <div>
              <h1 className="font-bold text-sm text-gray-900">ERP Migration Tool</h1>
              <p className="text-[10px] text-gray-400">D365 F&O</p>
            </div>
          </div>
        </div>

        <div className="flex-1 p-6">
          <p className="text-[10px] font-semibold text-gray-400 uppercase tracking-widest mb-4">
            Migration Steps
          </p>
          <div className="space-y-1">
            {STEPS.map((step, i) => {
              const isActive = i === currentStep;
              const isCompleted = i < currentStep;
              return (
                <div
                  key={i}
                  className={`flex items-center gap-3 px-3 py-3 rounded-lg transition-colors ${
                    isActive ? "bg-blue-50" : ""
                  }`}
                >
                  <div
                    className={`w-7 h-7 rounded-full flex items-center justify-center text-xs font-bold shrink-0 ${
                      isCompleted
                        ? "bg-green-500 text-white"
                        : isActive
                        ? "bg-blue-600 text-white"
                        : "bg-gray-200 text-gray-500"
                    }`}
                  >
                    {isCompleted ? <Check size={14} /> : i + 1}
                  </div>
                  <div className="min-w-0">
                    <p
                      className={`text-sm font-medium truncate ${
                        isActive ? "text-blue-700" : isCompleted ? "text-gray-700" : "text-gray-500"
                      }`}
                    >
                      {step.label}
                    </p>
                    <p className="text-[10px] text-gray-400 truncate">{step.desc}</p>
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        <div className="p-4 border-t border-gray-100">
          <button
            onClick={() => navigate("/")}
            className="text-xs text-gray-400 hover:text-gray-600 transition-colors"
          >
            ← Back to Dashboard
          </button>
        </div>
      </div>

      {/* ── Right: Step Content ── */}
      <div className="flex-1 flex flex-col overflow-hidden">
        <div className="flex-1 overflow-y-auto p-8">
          <div className="max-w-4xl mx-auto">
            {currentStep === 0 && <StepSelectSource />}
            {currentStep === 1 && <StepUploadFiles />}
            {currentStep === 2 && <StepReviewMapping />}
          </div>
        </div>

        {/* ── Bottom Navigation Bar ── */}
        <div className="border-t border-gray-200 bg-white px-8 py-4">
          <div className="max-w-4xl mx-auto flex justify-between">
            <button
              onClick={handleReset}
              className="px-5 py-2.5 border border-gray-300 rounded-lg text-sm font-medium text-gray-600 hover:bg-gray-50 transition-colors"
            >
              {currentStep === 0 ? "Reset" : "← Back"}
            </button>
            {currentStep < 2 ? (
              <button
                onClick={handleNext}
                className="px-6 py-2.5 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-sm font-medium transition-colors flex items-center gap-2"
              >
                Next <ArrowRight size={16} />
              </button>
            ) : (
              <button
                onClick={handleConfirm}
                className="px-6 py-2.5 bg-green-600 hover:bg-green-700 text-white rounded-lg text-sm font-medium transition-colors flex items-center gap-2"
              >
                <Check size={16} /> Confirm & Handoff to M2
              </button>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};