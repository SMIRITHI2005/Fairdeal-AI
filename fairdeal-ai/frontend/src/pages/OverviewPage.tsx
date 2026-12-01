import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowRight, AlertTriangle, CheckCircle2, Clock, Scale, ShieldAlert } from "lucide-react";
import {
  Area,
  CartesianGrid,
  ComposedChart,
  Line,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { fetchDashboardSummary, fetchDashboardTrends } from "../services/api";
import type { DashboardSummary, TrendPoint } from "../types";
import { CategoryTag, SeverityBadge, StatusBadge } from "../components/Badges";

export function OverviewPage() {
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [trends, setTrends] = useState<TrendPoint[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    async function load() {
      try {
        const [s, t] = await Promise.all([fetchDashboardSummary(), fetchDashboardTrends()]);
        if (active) {
          setSummary(s);
          setTrends(t);
        }
      } catch {
        if (active) setError("Unable to load command center summary. Ensure backend API is running.");
      } finally {
        if (active) setLoading(false);
      }
    }
    load();
    return () => {
      active = false;
    };
  }, []);

  if (loading) {
    return <div className="py-16 text-center text-sm text-lavender">Loading Audit Command Center...</div>;
  }

  if (error || !summary) {
    return (
      <div className="rounded-xl bg-white border border-terracotta/40 p-6 text-sm text-[#9C3D28]">
        {error || "No dashboard data available."}
      </div>
    );
  }

  const dist = summary.compliance_risk_distribution;
  const totalComp = Object.values(dist).reduce((a, b) => a + b, 0);

  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-end md:justify-between gap-4">
        <div>
          <p className="text-xs font-semibold uppercase tracking-widest text-lavender">
            Audit Command Center
          </p>
          <h1 className="text-2xl md:text-3xl font-semibold tracking-tight text-aubergine mt-1">
            F&amp;I Operations Health &amp; Priority Risk Signals
          </h1>
        </div>
        {summary.last_analysis_run && (
          <div className="text-xs text-lavender bg-white border border-aubergine/10 rounded-lg px-3.5 py-2">
            Last engine run:{" "}
            <span className="font-mono text-aubergine">
              {summary.last_analysis_run.completed_at.slice(0, 16).replace("T", " ")} UTC
            </span>
          </div>
        )}
      </div>

      {/* Focused Key Metrics (4 cards only — clean editorial hierarchy) */}
      <section className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="bg-white rounded-xl border border-aubergine/10 p-5 shadow-sm">
          <div className="flex items-center justify-between text-xs font-medium text-lavender">
            <span>Transactions Analysed</span>
            <CheckCircle2 className="w-4 h-4 text-aubergine/60" />
          </div>
          <div className="mt-2.5 text-2xl font-semibold text-aubergine tabular-nums">
            {summary.total_transactions_analysed.toLocaleString()}
          </div>
          <div className="mt-1 text-xs text-lavender tabular-nums">
            {summary.total_product_records.toLocaleString()} product evaluations
          </div>
        </div>

        <div className="bg-white rounded-xl border border-aubergine/10 p-5 shadow-sm">
          <div className="flex items-center justify-between text-xs font-medium text-lavender">
            <span>Requiring Attention</span>
            <ShieldAlert className="w-4 h-4 text-terracotta" />
          </div>
          <div className="mt-2.5 text-2xl font-semibold text-aubergine tabular-nums">
            {summary.findings_requiring_attention.toLocaleString()}
          </div>
          <div className="mt-1 text-xs text-lavender">Open or Under Review findings</div>
        </div>

        <div className="bg-white rounded-xl border border-aubergine/10 p-5 shadow-sm">
          <div className="flex items-center justify-between text-xs font-medium text-lavender">
            <span>Fairness Signals</span>
            <Scale className="w-4 h-4 text-mauve" />
          </div>
          <div className="mt-2.5 text-2xl font-semibold text-aubergine tabular-nums">
            {summary.fairness_signals_requiring_review}
          </div>
          <div className="mt-1 text-xs text-lavender">Comparable-group disparities for review</div>
        </div>

        <div className="bg-white rounded-xl border border-aubergine/10 p-5 shadow-sm">
          <div className="flex items-center justify-between text-xs font-medium text-lavender">
            <span>Compliance Risk Mix</span>
            <AlertTriangle className="w-4 h-4 text-aubergine/70" />
          </div>
          <div className="mt-2.5 text-2xl font-semibold text-aubergine tabular-nums">
            {totalComp}
          </div>
          <div className="mt-2 flex flex-wrap gap-1.5 text-[11px]">
            {["Critical", "High", "Medium", "Low"].map((sev) =>
              dist[sev] ? (
                <span
                  key={sev}
                  className="px-2 py-0.5 rounded bg-porcelain text-aubergine font-medium tabular-nums"
                >
                  {sev}: {dist[sev]}
                </span>
              ) : null
            )}
          </div>
        </div>
      </section>

      {/* Priority Investigations */}
      <section className="bg-white rounded-xl border border-aubergine/10 shadow-sm overflow-hidden">
        <div className="px-6 py-4 border-b border-aubergine/10 flex items-center justify-between">
          <div>
            <h2 className="text-base font-semibold text-aubergine">Priority Investigations</h2>
            <p className="text-xs text-lavender mt-0.5">
              Highest-risk signals requiring human verification across Compliance, Fairness, and ML Engines
            </p>
          </div>
          <Link
            to="/investigations"
            className="inline-flex items-center gap-1.5 text-xs font-semibold text-aubergine hover:text-terracotta transition-colors"
          >
            View all findings <ArrowRight className="w-3.5 h-3.5" />
          </Link>
        </div>

        <div className="divide-y divide-aubergine/10">
          {summary.priority_investigations.map((item) => (
            <div
              key={item.finding_id}
              className="px-6 py-4 flex flex-col md:flex-row md:items-center justify-between gap-4 hover:bg-porcelain/45 transition-colors"
            >
              <div className="space-y-1.5 min-w-0">
                <div className="flex flex-wrap items-center gap-2">
                  <CategoryTag category={item.category} />
                  <SeverityBadge severity={item.severity} />
                  <StatusBadge status={item.status} />
                  <span className="font-mono text-xs text-lavender">{item.finding_id}</span>
                </div>
                <h3 className="text-sm font-semibold text-aubergine">{item.title}</h3>
                <p className="text-xs text-lavender leading-relaxed">{item.short_explanation}</p>
                <div className="flex flex-wrap items-center gap-3 text-[11px] text-lavender pt-0.5">
                  {item.store_name && (
                    <span>
                      Store: <strong className="text-aubergine">{item.store_name}</strong> ({item.store_id})
                    </span>
                  )}
                  {item.advisor_id && (
                    <span>
                      Advisor: <strong className="text-aubergine">{item.advisor_name || item.advisor_id}</strong> ({item.advisor_id})
                    </span>
                  )}
                  <span>Date: {item.date}</span>
                </div>
              </div>

              <div className="shrink-0 flex items-center gap-4">
                <div className="text-right hidden sm:block">
                  <div className="text-[11px] text-lavender">Risk Score</div>
                  <div className="text-base font-semibold text-aubergine tabular-nums">
                    {item.risk_score.toFixed(1)}
                  </div>
                </div>
                <Link
                  to={`/investigations/${item.finding_id}`}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-aubergine px-3.5 py-2 text-xs font-semibold text-champagne hover:bg-aubergine/90 transition-colors"
                >
                  View Investigation <ArrowRight className="w-3.5 h-3.5" />
                </Link>
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* Bottom Split: Trend Visualization + Recent Activity */}
      <section className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 bg-white rounded-xl border border-aubergine/10 p-6 shadow-sm">
          <div className="mb-4">
            <h2 className="text-base font-semibold text-aubergine">Monthly Audit Signal Trend</h2>
            <p className="text-xs text-lavender mt-0.5">
              Detected compliance and transaction-level pricing anomalies across 14 months of vehicle sales
            </p>
          </div>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <ComposedChart data={trends} margin={{ top: 8, right: 12, left: -12, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E5DCE0" />
                <XAxis dataKey="month" tick={{ fontSize: 11, fill: "#82758C" }} />
                <YAxis yAxisId="left" tick={{ fontSize: 11, fill: "#82758C" }} />
                <YAxis yAxisId="right" orientation="right" tick={{ fontSize: 11, fill: "#82758C" }} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#FFFFFF",
                    borderColor: "#E8CDAA",
                    borderRadius: "8px",
                    fontSize: "12px",
                  }}
                />
                <Area
                  yAxisId="right"
                  type="monotone"
                  dataKey="transactions"
                  name="Transactions"
                  fill="#F3E8E1"
                  stroke="#B68AA5"
                  strokeWidth={1.5}
                />
                <Line
                  yAxisId="left"
                  type="monotone"
                  dataKey="compliance_findings"
                  name="Compliance Signals"
                  stroke="#D9826B"
                  strokeWidth={2.2}
                  dot={{ r: 3 }}
                />
                <Line
                  yAxisId="left"
                  type="monotone"
                  dataKey="anomaly_findings"
                  name="ML Price Anomalies"
                  stroke="#302238"
                  strokeWidth={2}
                  dot={{ r: 2.5 }}
                />
              </ComposedChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="bg-white rounded-xl border border-aubergine/10 p-6 shadow-sm flex flex-col">
          <div className="mb-4">
            <h2 className="text-base font-semibold text-aubergine">Recent Investigation Activity</h2>
            <p className="text-xs text-lavender mt-0.5">Latest status &amp; review transitions</p>
          </div>
          <div className="space-y-3 flex-1 overflow-y-auto max-h-64 pr-1">
            {summary.recent_investigation_activity.map((act, idx) => (
              <Link
                key={`${act.finding_id}-${idx}`}
                to={`/investigations/${act.finding_id}`}
                className="block rounded-lg border border-aubergine/10 bg-porcelain/40 px-3.5 py-2.5 hover:border-aubergine/30 transition-colors"
              >
                <div className="flex items-center justify-between text-xs">
                  <span className="font-mono font-semibold text-aubergine">{act.finding_id}</span>
                  <StatusBadge status={act.new_status} />
                </div>
                <p className="text-xs text-lavender mt-1 line-clamp-2">{act.comment}</p>
                <div className="flex items-center gap-1.5 text-[10px] text-lavender mt-1.5">
                  <Clock className="w-3 h-3" />
                  <span>
                    {act.changed_by} • {act.changed_at.slice(0, 16).replace("T", " ")}
                  </span>
                </div>
              </Link>
            ))}
          </div>
        </div>
      </section>
    </div>
  );
}
