import React, { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { listMigrations, deleteMigration } from "../services/api";
import type { MigrationSummary } from "../types";
import { Plus, Database, FileText, Clock, Play, Trash2 } from "lucide-react";
import { toast } from "sonner";

const STATUS_COLORS: Record<string, string> = {
  DRAFT: "bg-gray-100 text-gray-600",
  PROFILING: "bg-blue-100 text-blue-700",
  MAPPING: "bg-blue-100 text-blue-700",
  TRANSFORM: "bg-orange-100 text-orange-700",
  LOADING: "bg-orange-100 text-orange-700",
  RECONCILING: "bg-orange-100 text-orange-700",
  DONE: "bg-green-100 text-green-700",
  FAILED: "bg-red-100 text-red-700",
};

export const DashboardPage: React.FC = () => {
  const [migrations, setMigrations] = useState<MigrationSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [deletingId, setDeletingId] = useState<string | null>(null);
  const navigate = useNavigate();

  const loadMigrations = () => {
    listMigrations().then(setMigrations).catch(console.error).finally(() => setLoading(false));
  };

  useEffect(() => {
    loadMigrations();
  }, []);

  const handleDelete = async (id: string, name: string) => {
    if (!confirm(`Delete migration "${name}" and all its data? This cannot be undone.`)) return;
    setDeletingId(id);
    try {
      await deleteMigration(id);
      toast.success(`Migration "${name}" deleted`);
      setMigrations((prev) => prev.filter((m) => m.id !== id));
    } catch (error) {
      const err = error as { response?: { data?: { detail?: string } }; message?: string };
      toast.error("Failed to delete migration: " + (err.response?.data?.detail ?? err.message ?? "Unknown error"));
    } finally {
      setDeletingId(null);
    }
  };

  return (
    <div className="p-8">
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Migration Dashboard</h1>
          <p className="text-sm text-gray-500 mt-1">Manage your D365 F&O data migration projects</p>
        </div>
        <Link to="/migrations/new" className="btn-primary flex items-center gap-2">
          <Plus size={16} /> New Migration
        </Link>
      </div>

      <div className="grid grid-cols-3 gap-4 mb-8">
        <div className="bg-white p-5 rounded-xl shadow-sm border border-gray-200">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 bg-brand-100 rounded-lg flex items-center justify-center">
              <Database size={20} className="text-brand-600" />
            </div>
            <div>
              <p className="text-2xl font-bold text-gray-900">{migrations.length}</p>
              <p className="text-xs text-gray-500">Total Migrations</p>
            </div>
          </div>
        </div>
        <div className="bg-white p-5 rounded-xl shadow-sm border border-gray-200">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 bg-blue-100 rounded-lg flex items-center justify-center">
              <FileText size={20} className="text-blue-600" />
            </div>
            <div>
              <p className="text-2xl font-bold text-gray-900">
                {migrations.reduce((s, m) => s + m.table_count, 0)}
              </p>
              <p className="text-xs text-gray-500">Source Tables</p>
            </div>
          </div>
        </div>
        <div className="bg-white p-5 rounded-xl shadow-sm border border-gray-200">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 bg-orange-100 rounded-lg flex items-center justify-center">
              <Clock size={20} className="text-orange-600" />
            </div>
            <div>
              <p className="text-2xl font-bold text-gray-900">
                {migrations.filter((m) => m.status === "PROFILING").length}
              </p>
              <p className="text-xs text-gray-500">Pending M2 Profile</p>
            </div>
          </div>
        </div>
      </div>

      {loading ? (
        <div className="text-center py-12 text-gray-400">Loading...</div>
      ) : migrations.length === 0 ? (
        <div className="text-center py-16">
          <Database size={48} className="mx-auto mb-4 text-gray-300" />
          <h2 className="text-lg font-semibold text-gray-600 mb-1">No migrations yet</h2>
          <p className="text-sm text-gray-400 mb-4">Create your first migration.</p>
          <Link to="/migrations/new" className="btn-primary inline-flex items-center gap-2">
            <Plus size={16} /> Create Migration
          </Link>
        </div>
      ) : (
        <div className="bg-white rounded-xl shadow-sm border border-gray-200 overflow-hidden">
          <table className="w-full text-sm">
            <thead className="bg-gray-50 text-xs text-gray-500 uppercase">
              <tr>
                <th className="px-5 py-3 text-left">Migration</th>
                <th className="px-5 py-3 text-left">Source</th>
                <th className="px-5 py-3 text-center">Status</th>
                <th className="px-5 py-3 text-right">Tables</th>
                <th className="px-5 py-3 text-right">Rows</th>
                <th className="px-5 py-3 text-right">Created</th>
                <th className="px-5 py-3 text-center">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {migrations.map((m) => (
                <tr key={m.id} className="hover:bg-gray-50">
                  <td className="px-5 py-3.5 font-medium text-gray-900">{m.name}</td>
                  <td className="px-5 py-3.5 uppercase text-xs font-medium text-gray-500">
                    {m.source_adapter_type}
                  </td>
                  <td className="px-5 py-3.5 text-center">
                    <span className={`inline-block px-2 py-0.5 rounded text-[10px] font-semibold ${STATUS_COLORS[m.status] || "bg-gray-100 text-gray-600"}`}>
                      {m.status}
                    </span>
                  </td>
                  <td className="px-5 py-3.5 text-right text-gray-700">{m.table_count}</td>
                  <td className="px-5 py-3.5 text-right text-gray-700">{m.total_rows.toLocaleString()}</td>
                  <td className="px-5 py-3.5 text-right text-gray-500 text-xs">
                    {new Date(m.created_at).toLocaleDateString()}
                  </td>
                  <td className="px-5 py-3.5 text-center">
                    <div className="flex items-center justify-center gap-2">
                      {m.status !== "DONE" && (
                        <button
                          onClick={() => navigate(`/migrations/resume/${m.id}`)}
                          className="inline-flex items-center gap-1.5 text-xs font-medium text-brand-600 hover:text-brand-800 bg-brand-50 hover:bg-brand-100 px-3 py-1.5 rounded-lg transition-colors"
                        >
                          <Play size={12} /> Resume
                        </button>
                      )}
                      <button
                        onClick={() => handleDelete(m.id, m.name)}
                        disabled={deletingId === m.id}
                        className="inline-flex items-center gap-1.5 text-xs font-medium text-red-600 hover:text-red-800 bg-red-50 hover:bg-red-100 px-3 py-1.5 rounded-lg transition-colors disabled:opacity-50"
                      >
                        <Trash2 size={12} /> {deletingId === m.id ? "Deleting..." : "Delete"}
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
};