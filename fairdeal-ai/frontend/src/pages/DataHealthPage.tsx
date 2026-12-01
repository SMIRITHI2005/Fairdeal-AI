import React, { useEffect, useState } from "react";
import { CheckCircle2, Database, Lock, RefreshCw, ShieldCheck, Upload } from "lucide-react";
import {
  fetchDataHealth,
  fetchImportHistory,
  triggerControlledImport,
  triggerEngineRerun,
} from "../services/api";
import type { DataHealthSummary } from "../types";
import { useAuth } from "../hooks/useAuth";

export function DataHealthPage() {
  const { user, openLoginModal } = useAuth();
  const [health, setHealth] = useState<DataHealthSummary | null>(null);
  const [history, setHistory] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [banner, setBanner] = useState<string | null>(null);
  const [targetFile, setTargetFile] = useState("transactions.csv");
  const [selectedFile, setSelectedFile] = useState<File | null>(null);

  const loadAll = async () => {
    setLoading(true);
    try {
      const [h, hist] = await Promise.all([fetchDataHealth(), fetchImportHistory()]);
      setHealth(h);
      setHistory(hist);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAll();
  }, []);

  const handleDatasetReimport = async () => {
    setBusy(true);
    setBanner(null);
    try {
      const res = await triggerControlledImport();
      const inserted = res.imported_files.reduce(
        (acc: number, f: any) => acc + (f.records_inserted || 0),
        0
      );
      setBanner(
        `Idempotent import completed (${inserted} new rows inserted; existing rows preserved).`
      );
      await loadAll();
    } catch (err: any) {
      setBanner(err?.response?.data?.detail || "Import failed.");
    } finally {
      setBusy(false);
    }
  };

  const handleCsvUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedFile) return;
    setBusy(true);
    setBanner(null);
    try {
      const fd = new FormData();
      fd.append("target_file", targetFile);
      fd.append("rerun_engines", "true");
      fd.append("uploaded_file", selectedFile);
      const res = await triggerControlledImport(fd);
      const item = res.imported_files[0];
      setBanner(`${item.file_name}: ${item.validation_summary}`);
      setSelectedFile(null);
      await loadAll();
    } catch (err: any) {
      setBanner(err?.response?.data?.detail || "CSV upload rejected.");
    } finally {
      setBusy(false);
    }
  };

  const handleEngineRerun = async () => {
    setBusy(true);
    setBanner(null);
    try {
      const res = await triggerEngineRerun();
      setBanner(
        `Analytical engines completed (${res.compliance_findings_count} compliance, ${res.anomaly_findings_count} anomaly, ${res.fairness_findings_count} fairness). Manager reviews preserved.`
      );
      await loadAll();
    } catch (err: any) {
      setBanner(err?.response?.data?.detail || "Engine rerun failed.");
    } finally {
      setBusy(false);
    }
  };

  if (loading || !health) {
    return <div className="py-16 text-center text-sm text-lavender">Inspecting Data Health...</div>;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-end justify-between gap-4">
        <div>
          <p className="text-xs font-semibold uppercase tracking-widest text-lavender">
            Dataset Governance &amp; Integrity
          </p>
          <h1 className="text-2xl font-semibold tracking-tight text-aubergine mt-1">
            Data Health &amp; Controlled Ingestion
          </h1>
        </div>

        <div className="inline-flex items-center gap-2 rounded-lg bg-white border border-aubergine/15 px-3.5 py-2 text-xs font-semibold text-aubergine">
          <CheckCircle2 className="w-4 h-4 text-emerald-700" />
          Validation Status: {health.overall_status}
        </div>
      </div>

      {banner && (
        <div className="rounded-xl bg-white border border-champagne px-4 py-3 text-xs text-aubergine shadow-sm">
          {banner}
        </div>
      )}

      {/* Summary Strip */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 text-xs">
        <div className="bg-white rounded-xl border border-aubergine/10 p-5 shadow-sm">
          <div className="text-lavender">Total Records in SQLite</div>
          <div className="text-2xl font-semibold text-aubergine tabular-nums mt-1.5">
            {health.total_records_in_db.toLocaleString()}
          </div>
        </div>
        <div className="bg-white rounded-xl border border-aubergine/10 p-5 shadow-sm">
          <div className="text-lavender">Referential Integrity Issues</div>
          <div className="text-2xl font-semibold text-aubergine tabular-nums mt-1.5">
            {health.total_integrity_errors}
          </div>
        </div>
        <div className="bg-white rounded-xl border border-aubergine/10 p-5 shadow-sm">
          <div className="text-lavender">Duplicate Primary IDs</div>
          <div className="text-2xl font-semibold text-aubergine tabular-nums mt-1.5">
            {health.total_duplicate_ids}
          </div>
        </div>
        <div className="bg-aubergine text-white rounded-xl p-5 shadow-sm">
          <div className="flex items-center gap-1.5 text-champagne font-semibold">
            <ShieldCheck className="w-4 h-4" /> Ground-Truth Isolation
          </div>
          <div className="text-xs text-white/85 mt-1.5 leading-relaxed">
            {health.ground_truth_excluded_from_engines
              ? "test_ground_truth.csv is strictly excluded from detection engines."
              : "Warning"}
          </div>
        </div>
      </div>

      {/* Imported Files Table */}
      <div className="bg-white rounded-xl border border-aubergine/10 p-6 shadow-sm">
        <h2 className="text-base font-semibold text-aubergine mb-4 flex items-center gap-2">
          <Database className="w-4 h-4 text-lavender" /> Imported Dataset Tables
        </h2>
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse text-xs">
            <thead>
              <tr className="border-b border-aubergine/15 text-lavender">
                <th className="py-2 pr-4 font-semibold">File Name</th>
                <th className="py-2 px-3 font-semibold text-right">Records in DB</th>
                <th className="py-2 px-3 font-semibold text-right">Missing Cells</th>
                <th className="py-2 px-3 font-semibold text-right">Duplicates</th>
                <th className="py-2 px-3 font-semibold text-right">Integrity Errors</th>
                <th className="py-2 px-3 font-semibold">Status</th>
                <th className="py-2 pl-3 font-semibold">Last Imported</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-aubergine/10 tabular-nums">
              {health.files.map((f) => (
                <tr key={f.file_name} className="hover:bg-porcelain/35">
                  <td className="py-2.5 pr-4 font-mono font-medium text-aubergine">{f.file_name}</td>
                  <td className="py-2.5 px-3 text-right font-semibold">{f.records_in_db.toLocaleString()}</td>
                  <td className="py-2.5 px-3 text-right text-lavender">{f.missing_values_count.toLocaleString()}</td>
                  <td className="py-2.5 px-3 text-right">{f.duplicate_ids_count}</td>
                  <td className="py-2.5 px-3 text-right">{f.integrity_errors_count}</td>
                  <td className="py-2.5 px-3">
                    <span className="px-2 py-0.5 rounded-full text-[11px] font-medium bg-porcelain text-aubergine border border-champagne">
                      {f.validation_status}
                    </span>
                  </td>
                  <td className="py-2.5 pl-3 text-lavender">
                    {f.last_imported_at ? f.last_imported_at.slice(0, 19).replace("T", " ") : "—"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Controlled CSV Import & Engine Rerun */}
      <div className="bg-white rounded-xl border border-aubergine/10 p-6 shadow-sm space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
          <div>
            <h2 className="text-base font-semibold text-aubergine">Controlled Import &amp; Analysis</h2>
            <p className="text-xs text-lavender">
              Idempotent append-only ingestion: existing database records are never overwritten.
            </p>
          </div>
          {!user && (
            <button
              onClick={openLoginModal}
              className="inline-flex items-center gap-1.5 rounded-lg bg-aubergine text-champagne px-3.5 py-2 text-xs font-semibold"
            >
              <Lock className="w-3.5 h-3.5" /> Sign In for Import Actions
            </button>
          )}
        </div>

        {user && (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 pt-2">
            <div className="rounded-lg border border-aubergine/10 bg-porcelain/40 p-4 space-y-3">
              <div className="text-xs font-semibold text-aubergine">Dataset Directory Actions</div>
              <div className="flex flex-wrap gap-2.5">
                <button
                  onClick={handleDatasetReimport}
                  disabled={busy}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-aubergine text-champagne px-3.5 py-2 text-xs font-semibold hover:bg-aubergine/90 disabled:opacity-50"
                >
                  <RefreshCw className="w-3.5 h-3.5" /> Verify &amp; Re-Import Dataset Folder
                </button>
                <button
                  onClick={handleEngineRerun}
                  disabled={busy}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-aubergine text-aubergine bg-white px-3.5 py-2 text-xs font-semibold hover:bg-porcelain disabled:opacity-50"
                >
                  Rerun All 3 Engines
                </button>
              </div>
            </div>

            <form
              onSubmit={handleCsvUpload}
              className="rounded-lg border border-aubergine/10 bg-porcelain/40 p-4 space-y-3"
            >
              <div className="text-xs font-semibold text-aubergine">Controlled Single-CSV Upload</div>
              <div className="flex flex-wrap items-center gap-2">
                <select
                  value={targetFile}
                  onChange={(e) => setTargetFile(e.target.value)}
                  className="rounded-lg border border-aubergine/20 bg-white px-2.5 py-1.5 text-xs text-aubergine"
                >
                  {health.files.map((f) => (
                    <option key={f.file_name} value={f.file_name}>
                      {f.file_name}
                    </option>
                  ))}
                </select>
                <input
                  type="file"
                  accept=".csv"
                  onChange={(e) => setSelectedFile(e.target.files?.[0] || null)}
                  className="text-xs text-lavender"
                />
                <button
                  type="submit"
                  disabled={busy || !selectedFile}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-aubergine text-champagne px-3.5 py-1.5 text-xs font-semibold disabled:opacity-50"
                >
                  <Upload className="w-3.5 h-3.5" /> Import CSV
                </button>
              </div>
            </form>
          </div>
        )}
      </div>

      {/* Recent Import Log */}
      {history.length > 0 && (
        <div className="bg-white rounded-xl border border-aubergine/10 p-6 shadow-sm">
          <h3 className="text-sm font-semibold text-aubergine mb-3">Recent Import Log</h3>
          <div className="space-y-2 max-h-56 overflow-y-auto text-xs">
            {history.slice(0, 12).map((h) => (
              <div
                key={h.import_id}
                className="flex flex-col sm:flex-row sm:items-center justify-between gap-1 rounded-lg bg-porcelain/35 px-3 py-2 border border-aubergine/10"
              >
                <div>
                  <span className="font-mono font-semibold text-aubergine">{h.file_name}</span>{" "}
                  <span className="text-lavender">— {h.validation_summary}</span>
                </div>
                <span className="text-[11px] text-lavender shrink-0">
                  {h.imported_by} • {h.imported_at.slice(0, 16).replace("T", " ")}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
