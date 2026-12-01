import React from "react";

const SEVERITY_STYLES: Record<string, string> = {
  Critical: "bg-terracotta/15 text-[#9C3D28] border-terracotta/40",
  High: "bg-terracotta/10 text-terracotta border-terracotta/30",
  Medium: "bg-champagne/40 text-aubergine border-champagne",
  Low: "bg-mauve/15 text-aubergine border-mauve/40",
  Info: "bg-lavender/10 text-lavender border-lavender/30",
};

const STATUS_STYLES: Record<string, string> = {
  Open: "bg-terracotta/12 text-[#9C3D28] border-terracotta/30",
  "Under Review": "bg-champagne/45 text-aubergine border-champagne",
  Resolved: "bg-emerald-50 text-emerald-800 border-emerald-200",
  Dismissed: "bg-lavender/10 text-lavender border-lavender/30",
};

export function SeverityBadge({ severity }: { severity: string }) {
  const cls = SEVERITY_STYLES[severity] || SEVERITY_STYLES.Info;
  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border ${cls}`}>
      {severity}
    </span>
  );
}

export function StatusBadge({ status }: { status: string }) {
  const cls = STATUS_STYLES[status] || STATUS_STYLES.Open;
  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border ${cls}`}>
      {status}
    </span>
  );
}

export function CategoryTag({ category }: { category: string }) {
  const map: Record<string, string> = {
    Compliance: "bg-aubergine text-champagne",
    Anomaly: "bg-mauve/25 text-aubergine",
    Fairness: "bg-champagne/50 text-aubergine",
  };
  return (
    <span className={`inline-flex items-center px-2 py-0.5 rounded text-[11px] font-semibold tracking-wide uppercase ${map[category] || "bg-porcelain text-aubergine"}`}>
      {category}
    </span>
  );
}
