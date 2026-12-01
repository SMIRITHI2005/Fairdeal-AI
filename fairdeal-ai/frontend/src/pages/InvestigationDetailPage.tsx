import React, { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft, CheckCircle2, FileText, Lock, MessageSquarePlus, ShieldAlert } from "lucide-react";
import { addFindingNote, fetchFindingDetail, updateFindingStatus } from "../services/api";
import type { FindingDetailResponse } from "../types";
import { CategoryTag, SeverityBadge, StatusBadge } from "../components/Badges";
import { useAuth } from "../hooks/useAuth";

const STATUS_OPTIONS = ["Open", "Under Review", "Resolved", "Dismissed"];

export function InvestigationDetailPage() {
  const { findingId } = useParams<{ findingId: string }>();
  const { user, openLoginModal } = useAuth();
  const [data, setData] = useState<FindingDetailResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [newStatus, setNewStatus] = useState("Under Review");
  const [statusComment, setStatusComment] = useState("");
  const [noteText, setNoteText] = useState("");
  const [saving, setSaving] = useState(false);
  const [actionMsg, setActionMsg] = useState<string | null>(null);

  const loadDetail = async () => {
    if (!findingId) return;
    setLoading(true);
    try {
      const res = await fetchFindingDetail(findingId);
      setData(res);
      setNewStatus(res.finding.status);
    } catch {
      setError("Could not load investigation detail.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadDetail();
  }, [findingId]);

  const handleStatusUpdate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!findingId || !user) return;
    setSaving(true);
    setActionMsg(null);
    try {
      await updateFindingStatus(findingId, newStatus, statusComment.trim() || undefined);
      setStatusComment("");
      setActionMsg(`Status updated to "${newStatus}".`);
      await loadDetail();
    } catch (err: any) {
      setActionMsg(err?.response?.data?.detail || "Status update failed.");
    } finally {
      setSaving(false);
    }
  };

  const handleAddNote = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!findingId || !user || !noteText.trim()) return;
    setSaving(true);
    setActionMsg(null);
    try {
      await addFindingNote(findingId, noteText.trim());
      setNoteText("");
      setActionMsg("Investigation note added.");
      await loadDetail();
    } catch (err: any) {
      setActionMsg(err?.response?.data?.detail || "Could not save note.");
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return <div className="py-16 text-center text-sm text-lavender">Loading Investigation Dossier...</div>;
  }

  if (error || !data) {
    return (
      <div className="rounded-xl bg-white border border-terracotta/40 p-6 text-sm text-[#9C3D28]">
        {error || "Finding not found."}
      </div>
    );
  }

  const { finding, context } = data;

  return (
    <div className="space-y-6">
      <Link
        to="/investigations"
        className="inline-flex items-center gap-1.5 text-xs font-semibold text-lavender hover:text-aubergine transition-colors"
      >
        <ArrowLeft className="w-3.5 h-3.5" /> Back to Investigations
      </Link>

      {/* Dossier Header */}
      <div className="bg-white rounded-xl border border-aubergine/10 p-6 shadow-sm">
        <div className="flex flex-col lg:flex-row lg:items-start justify-between gap-4">
          <div className="space-y-2">
            <div className="flex flex-wrap items-center gap-2">
              <CategoryTag category={finding.category} />
              <SeverityBadge severity={finding.severity} />
              <StatusBadge status={finding.status} />
              <span className="font-mono text-xs text-lavender">{finding.finding_id}</span>
            </div>
            <h1 className="text-xl md:text-2xl font-semibold text-aubergine">{finding.title}</h1>
            <p className="text-xs text-lavender">
              Engine: <strong className="text-aubergine">{finding.engine_source}</strong> • Method:{" "}
              <strong className="text-aubergine">{finding.rule_or_method}</strong> • Classification:{" "}
              <strong className="text-aubergine">{finding.finding_classification}</strong>
            </p>
          </div>

          <div className="shrink-0 rounded-xl bg-porcelain border border-champagne px-5 py-3 text-right">
            <div className="text-[11px] uppercase tracking-wider text-lavender font-semibold">
              Transparent Risk Score
            </div>
            <div className="text-2xl font-semibold text-aubergine tabular-nums">
              {finding.risk_score.toFixed(1)} <span className="text-xs font-normal text-lavender">/ 100</span>
            </div>
            <div className="text-[11px] text-lavender mt-0.5 max-w-xs">{finding.risk_rationale}</div>
          </div>
        </div>
      </div>

      {/* Investigation Intelligence Narrative */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="bg-white rounded-xl border border-aubergine/10 p-5 shadow-sm">
          <div className="text-xs font-semibold uppercase tracking-wider text-lavender mb-2">
            1. What Happened
          </div>
          <p className="text-sm text-aubergine leading-relaxed">{finding.what_happened}</p>
        </div>

        <div className="bg-white rounded-xl border border-aubergine/10 p-5 shadow-sm">
          <div className="text-xs font-semibold uppercase tracking-wider text-lavender mb-2">
            2. Why It Was Flagged
          </div>
          <p className="text-sm text-aubergine leading-relaxed">{finding.why_flagged}</p>
          {finding.comparable_group && (
            <div className="mt-3 pt-2.5 border-t border-aubergine/10 text-xs text-lavender">
              Comparable Baseline: <strong className="text-aubergine">{finding.comparable_group}</strong>
            </div>
          )}
        </div>

        <div className="bg-aubergine text-white rounded-xl p-5 shadow-sm">
          <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-champagne mb-2">
            <ShieldAlert className="w-4 h-4" />
            3. Recommended Next Action
          </div>
          <p className="text-sm text-white/95 leading-relaxed">{finding.recommended_action}</p>
        </div>
      </div>

      {/* Main Split: Supporting Evidence + Relevant Deal Context vs Manager Review Controls */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 space-y-6">
          {/* Visual Evidence Panel */}
          <div className="bg-white rounded-xl border border-aubergine/10 p-6 shadow-sm">
            <h2 className="text-base font-semibold text-aubergine mb-1">Supporting Evidence</h2>
            <p className="text-xs text-lavender mb-4">
              Direct expected-vs-actual measurements extracted from source records
            </p>

            <div className="space-y-3">
              {finding.evidence_items.map((ev) => (
                <div
                  key={ev.id}
                  className="rounded-xl border border-aubergine/10 bg-porcelain/45 p-4 space-y-2.5"
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-xs font-semibold text-aubergine">
                      {ev.evidence_type} — {ev.label}
                    </span>
                    {ev.metric_value && (
                      <span className="font-mono text-xs font-semibold px-2.5 py-0.5 rounded bg-aubergine text-champagne">
                        {ev.metric_value}
                      </span>
                    )}
                  </div>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
                    <div className="rounded-lg bg-white p-3 border border-aubergine/10">
                      <div className="text-[11px] uppercase tracking-wide text-lavender">Expected / Baseline</div>
                      <div className="mt-1 font-medium text-aubergine">{ev.expected_value || "—"}</div>
                    </div>
                    <div className="rounded-lg bg-white p-3 border border-terracotta/30">
                      <div className="text-[11px] uppercase tracking-wide text-terracotta">Actual Observed</div>
                      <div className="mt-1 font-medium text-aubergine">{ev.actual_value || "—"}</div>
                    </div>
                  </div>
                  {ev.comparison_baseline && (
                    <div className="text-[11px] text-lavender">
                      Reference Group: <span className="text-aubergine font-medium">{ev.comparison_baseline}</span>
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>

          {/* Relevant Deal & Policy Context (only fields relevant to this finding) */}
          <div className="bg-white rounded-xl border border-aubergine/10 p-6 shadow-sm">
            <h2 className="text-base font-semibold text-aubergine mb-4">Relevant Source Context</h2>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
              {context.store && (
                <div className="rounded-lg bg-porcelain/40 p-3.5 border border-aubergine/10">
                  <div className="font-semibold text-aubergine mb-1.5">Dealership Store</div>
                  <div>{context.store.store_name} ({context.store.store_id})</div>
                  <div className="text-lavender mt-0.5">{context.store.region} • {context.store.state}</div>
                </div>
              )}

              {context.advisor && (
                <div className="rounded-lg bg-porcelain/40 p-3.5 border border-aubergine/10">
                  <div className="font-semibold text-aubergine mb-1.5">F&amp;I Advisor</div>
                  <div>{context.advisor.advisor_name} ({context.advisor.advisor_id})</div>
                  <div className="text-lavender mt-0.5">
                    {context.advisor.advisor_role} • {context.advisor.experience_years} yrs exp • Training:{" "}
                    {context.advisor.training_completed ? "Completed" : "Incomplete"}
                  </div>
                </div>
              )}

              {context.transaction && (
                <div className="rounded-lg bg-porcelain/40 p-3.5 border border-aubergine/10">
                  <div className="font-semibold text-aubergine mb-1.5">Vehicle Transaction</div>
                  <div className="font-mono">{context.transaction.transaction_id} • {context.transaction.transaction_date}</div>
                  <div className="mt-0.5">{context.transaction.vehicle}</div>
                  <div className="text-lavender mt-0.5">
                    {context.transaction.financing_type} ({context.transaction.loan_term_months}m) • Vehicle $
                    {Number(context.transaction.vehicle_price).toLocaleString(undefined, { minimumFractionDigits: 2 })}
                  </div>
                </div>
              )}

              {context.transaction_product && (
                <div className="rounded-lg bg-porcelain/40 p-3.5 border border-aubergine/10">
                  <div className="font-semibold text-aubergine mb-1.5">Evaluated F&amp;I Product</div>
                  <div>
                    {context.transaction_product.product_type} ({context.transaction_product.coverage_level},{" "}
                    {context.transaction_product.coverage_term_months}m)
                  </div>
                  <div className="text-lavender mt-0.5">
                    Status: {context.transaction_product.product_status} • Eligibility:{" "}
                    {context.transaction_product.eligibility_status}
                  </div>
                  <div className="text-lavender mt-0.5">
                    Billed: ${context.transaction_product.product_price ?? "—"} • Approved: $
                    {context.transaction_product.approved_price ?? "—"}
                  </div>
                </div>
              )}

              {context.consent_disclosure && (
                <div className="rounded-lg bg-porcelain/40 p-3.5 border border-aubergine/10">
                  <div className="font-semibold text-aubergine mb-1.5">Consent &amp; Disclosure</div>
                  <div>
                    Consent: {context.consent_disclosure.consent_status} • Disclosure:{" "}
                    {context.consent_disclosure.disclosure_status}
                  </div>
                  <div className="text-lavender mt-0.5">
                    Doc: {context.consent_disclosure.document_reference || "Missing"} • Signature:{" "}
                    {context.consent_disclosure.digital_signature_status}
                  </div>
                </div>
              )}

              {context.applicable_policy && (
                <div className="rounded-lg bg-porcelain/40 p-3.5 border border-aubergine/10">
                  <div className="font-semibold text-aubergine mb-1.5">Governing Synthetic Policy</div>
                  <div>
                    {context.applicable_policy.policy_id} ({context.applicable_policy.policy_version})
                  </div>
                  <div className="text-lavender mt-0.5">
                    Range: ${context.applicable_policy.approved_price_range} • Threshold: $
                    {context.applicable_policy.approval_threshold}
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>

        {/* Manager Investigation Workflow Panel */}
        <div className="space-y-6">
          <div className="bg-white rounded-xl border border-aubergine/10 p-6 shadow-sm space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="text-base font-semibold text-aubergine">Investigation Review</h2>
              <StatusBadge status={finding.status} />
            </div>

            {actionMsg && (
              <div className="rounded-lg bg-porcelain border border-champagne px-3 py-2 text-xs text-aubergine flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 text-aubergine shrink-0" />
                <span>{actionMsg}</span>
              </div>
            )}

            {!user ? (
              <div className="rounded-lg bg-porcelain/60 border border-aubergine/10 p-4 space-y-3">
                <p className="text-xs text-lavender leading-relaxed">
                  Manager authentication is required to update investigation status or add audit notes.
                </p>
                <button
                  onClick={openLoginModal}
                  className="w-full inline-flex items-center justify-center gap-2 rounded-lg bg-aubergine text-champagne text-xs font-semibold py-2.5 hover:bg-aubergine/90"
                >
                  <Lock className="w-3.5 h-3.5" /> Sign In as Manager
                </button>
              </div>
            ) : (
              <>
                <form onSubmit={handleStatusUpdate} className="space-y-3">
                  <div>
                    <label className="block text-xs font-medium text-aubergine mb-1">
                      Review Status
                    </label>
                    <select
                      value={newStatus}
                      onChange={(e) => setNewStatus(e.target.value)}
                      className="w-full rounded-lg border border-aubergine/20 px-3 py-2 text-xs text-aubergine bg-white"
                    >
                      {STATUS_OPTIONS.map((opt) => (
                        <option key={opt} value={opt}>
                          {opt}
                        </option>
                      ))}
                    </select>
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-aubergine mb-1">
                      Transition Comment (optional)
                    </label>
                    <input
                      type="text"
                      value={statusComment}
                      onChange={(e) => setStatusComment(e.target.value)}
                      placeholder="Reason for status change..."
                      className="w-full rounded-lg border border-aubergine/20 px-3 py-2 text-xs text-aubergine"
                    />
                  </div>
                  <button
                    type="submit"
                    disabled={saving}
                    className="w-full rounded-lg bg-aubergine text-champagne text-xs font-semibold py-2 hover:bg-aubergine/90 disabled:opacity-60"
                  >
                    Update Status
                  </button>
                </form>

                <form onSubmit={handleAddNote} className="pt-4 border-t border-aubergine/10 space-y-2.5">
                  <label className="block text-xs font-medium text-aubergine">
                    Add Investigation Note
                  </label>
                  <textarea
                    rows={3}
                    value={noteText}
                    onChange={(e) => setNoteText(e.target.value)}
                    placeholder="Document manager verification findings or follow-up steps..."
                    className="w-full rounded-lg border border-aubergine/20 px-3 py-2 text-xs text-aubergine"
                  />
                  <button
                    type="submit"
                    disabled={saving || !noteText.trim()}
                    className="w-full inline-flex items-center justify-center gap-1.5 rounded-lg border border-aubergine text-aubergine text-xs font-semibold py-2 hover:bg-porcelain disabled:opacity-50"
                  >
                    <MessageSquarePlus className="w-3.5 h-3.5" /> Save Note
                  </button>
                </form>
              </>
            )}
          </div>

          {/* Notes & History */}
          <div className="bg-white rounded-xl border border-aubergine/10 p-6 shadow-sm space-y-4">
            <h3 className="text-sm font-semibold text-aubergine flex items-center gap-2">
              <FileText className="w-4 h-4 text-lavender" /> Audit Notes &amp; History
            </h3>

            {finding.notes.length > 0 && (
              <div className="space-y-2">
                {finding.notes.map((n) => (
                  <div key={n.id} className="rounded-lg bg-porcelain/50 p-3 text-xs border border-aubergine/10">
                    <div className="text-aubergine font-medium">{n.note_text}</div>
                    <div className="text-[10px] text-lavender mt-1">
                      @{n.author} • {n.created_at.slice(0, 16).replace("T", " ")}
                    </div>
                  </div>
                ))}
              </div>
            )}

            <div className="space-y-2 pt-2 border-t border-aubergine/10">
              {finding.history.map((h) => (
                <div key={h.id} className="text-xs flex items-start justify-between gap-2">
                  <div>
                    <span className="font-medium text-aubergine">
                      {h.previous_status ? `${h.previous_status} → ` : ""}
                      {h.new_status}
                    </span>
                    {h.comment && <p className="text-[11px] text-lavender">{h.comment}</p>}
                  </div>
                  <span className="text-[10px] text-lavender shrink-0">
                    {h.changed_by} • {h.changed_at.slice(0, 10)}
                  </span>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
