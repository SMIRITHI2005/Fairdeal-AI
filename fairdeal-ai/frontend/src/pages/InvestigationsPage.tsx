import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ChevronLeft, ChevronRight, Search } from "lucide-react";
import { fetchFindings } from "../services/api";
import type { FindingSummary } from "../types";
import { CategoryTag, SeverityBadge, StatusBadge } from "../components/Badges";

const CATEGORY_TABS = [
  { label: "All", value: "All" },
  { label: "Compliance", value: "Compliance" },
  { label: "Anomalies", value: "Anomaly" },
  { label: "Fairness", value: "Fairness" },
];

export function InvestigationsPage() {
  const [category, setCategory] = useState("All");
  const [severity, setSeverity] = useState("All");
  const [status, setStatus] = useState("All");
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);
  const [items, setItems] = useState<FindingSummary[]>([]);
  const [loading, setLoading] = useState(true);

  const pageSize = 20;

  useEffect(() => {
    let active = true;
    setLoading(true);
    fetchFindings({
      category: category === "All" ? undefined : category,
      severity: severity === "All" ? undefined : severity,
      status: status === "All" ? undefined : status,
      search: search.trim() || undefined,
      page,
      page_size: pageSize,
    })
      .then((res) => {
        if (active) {
          setItems(res.items);
          setTotal(res.total);
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [category, severity, status, search, page]);

  const totalPages = Math.max(1, Math.ceil(total / pageSize));

  return (
    <div className="space-y-6">
      <div>
        <p className="text-xs font-semibold uppercase tracking-widest text-lavender">
          Investigation Queue
        </p>
        <h1 className="text-2xl font-semibold tracking-tight text-aubergine mt-1">
          Audit Findings &amp; Human Review
        </h1>
      </div>

      {/* Category Tabs & Filters */}
      <div className="bg-white rounded-xl border border-aubergine/10 p-4 shadow-sm space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="inline-flex rounded-lg bg-porcelain p-1">
            {CATEGORY_TABS.map((tab) => (
              <button
                key={tab.value}
                onClick={() => {
                  setCategory(tab.value);
                  setPage(1);
                }}
                className={`px-3.5 py-1.5 rounded-md text-xs font-semibold transition-colors ${
                  category === tab.value
                    ? "bg-aubergine text-champagne shadow-sm"
                    : "text-aubergine/75 hover:text-aubergine"
                }`}
              >
                {tab.label}
              </button>
            ))}
          </div>

          <div className="text-xs text-lavender tabular-nums">
            Showing <strong className="text-aubergine">{items.length}</strong> of{" "}
            <strong className="text-aubergine">{total}</strong> findings
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-4 gap-3">
          <div className="md:col-span-2 relative">
            <Search className="w-4 h-4 text-lavender absolute left-3 top-2.5" />
            <input
              type="text"
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                setPage(1);
              }}
              placeholder="Search finding ID, transaction ID, advisor, or rule..."
              className="w-full rounded-lg border border-aubergine/20 pl-9 pr-3 py-2 text-xs text-aubergine focus:outline-none focus:border-aubergine"
            />
          </div>

          <select
            value={severity}
            onChange={(e) => {
              setSeverity(e.target.value);
              setPage(1);
            }}
            className="rounded-lg border border-aubergine/20 px-3 py-2 text-xs text-aubergine bg-white focus:outline-none focus:border-aubergine"
          >
            <option value="All">All Severities</option>
            <option value="Critical">Critical</option>
            <option value="High">High</option>
            <option value="Medium">Medium</option>
            <option value="Low">Low</option>
          </select>

          <select
            value={status}
            onChange={(e) => {
              setStatus(e.target.value);
              setPage(1);
            }}
            className="rounded-lg border border-aubergine/20 px-3 py-2 text-xs text-aubergine bg-white focus:outline-none focus:border-aubergine"
          >
            <option value="All">All Review Statuses</option>
            <option value="Open">Open</option>
            <option value="Under Review">Under Review</option>
            <option value="Resolved">Resolved</option>
            <option value="Dismissed">Dismissed</option>
          </select>
        </div>
      </div>

      {/* Findings List */}
      <div className="bg-white rounded-xl border border-aubergine/10 shadow-sm overflow-hidden">
        {loading ? (
          <div className="py-12 text-center text-sm text-lavender">Loading investigations...</div>
        ) : items.length === 0 ? (
          <div className="py-12 text-center text-sm text-lavender">
            No findings match your current filters.
          </div>
        ) : (
          <div className="divide-y divide-aubergine/10">
            {items.map((item) => (
              <Link
                key={item.finding_id}
                to={`/investigations/${item.finding_id}`}
                className="block px-6 py-4 hover:bg-porcelain/50 transition-colors"
              >
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                  <div className="space-y-1 min-w-0">
                    <div className="flex flex-wrap items-center gap-2">
                      <CategoryTag category={item.category} />
                      <SeverityBadge severity={item.severity} />
                      <StatusBadge status={item.status} />
                      <span className="font-mono text-xs text-lavender">{item.finding_id}</span>
                      {item.transaction_id && (
                        <span className="font-mono text-xs text-aubergine/75">
                          {item.transaction_id}
                        </span>
                      )}
                    </div>
                    <h2 className="text-sm font-semibold text-aubergine">{item.title}</h2>
                    <p className="text-xs text-lavender line-clamp-1">{item.summary}</p>
                  </div>

                  <div className="shrink-0 flex sm:flex-col items-end justify-between text-right gap-1">
                    <div className="text-xs font-semibold text-aubergine tabular-nums">
                      Score {item.risk_score.toFixed(1)}
                    </div>
                    <div className="text-[11px] text-lavender">
                      {item.store_id || "Network"} {item.advisor_id ? `• ${item.advisor_id}` : ""}
                    </div>
                  </div>
                </div>
              </Link>
            ))}
          </div>
        )}

        {/* Pagination */}
        <div className="px-6 py-3 bg-porcelain/40 border-t border-aubergine/10 flex items-center justify-between text-xs text-lavender">
          <span>
            Page <strong className="text-aubergine">{page}</strong> of{" "}
            <strong className="text-aubergine">{totalPages}</strong>
          </span>
          <div className="flex items-center gap-2">
            <button
              disabled={page <= 1}
              onClick={() => setPage((p) => Math.max(1, p - 1))}
              className="inline-flex items-center gap-1 px-3 py-1.5 rounded-md border border-aubergine/20 bg-white text-aubergine disabled:opacity-40"
            >
              <ChevronLeft className="w-3.5 h-3.5" /> Prev
            </button>
            <button
              disabled={page >= totalPages}
              onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
              className="inline-flex items-center gap-1 px-3 py-1.5 rounded-md border border-aubergine/20 bg-white text-aubergine disabled:opacity-40"
            >
              Next <ChevronRight className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
