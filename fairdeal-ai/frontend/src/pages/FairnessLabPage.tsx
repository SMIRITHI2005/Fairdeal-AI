import React, { useEffect, useState } from "react";
import { AlertCircle, Info, Play, Scale, SlidersHorizontal } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  fetchAnalyticsFilters,
  fetchFairnessLab,
  simulateFairnessPrice,
} from "../services/api";
import type {
  AnalyticsFilters,
  FairnessLabResponse,
  FairnessSimulationResponse,
} from "../types";

export function FairnessLabPage() {
  const [filters, setFilters] = useState<AnalyticsFilters | null>(null);
  const [productType, setProductType] = useState("Extended Warranty");
  const [storeId, setStoreId] = useState("");
  const [advisorId, setAdvisorId] = useState("");
  const [metric, setMetric] = useState<"offer_rate" | "purchase_rate" | "pricing">("offer_rate");

  const [labData, setLabData] = useState<FairnessLabResponse | null>(null);
  const [loading, setLoading] = useState(true);

  // What-If Simulator state
  const [simProduct, setSimProduct] = useState("GAP Insurance");
  const [simStore, setSimStore] = useState("STORE001");
  const [simGroupBy, setSimGroupBy] = useState<"advisor_id" | "store_id" | "customer_segment">("advisor_id");
  const [simRefPrice, setSimRefPrice] = useState("750");
  const [simResult, setSimResult] = useState<FairnessSimulationResponse | null>(null);
  const [simLoading, setSimLoading] = useState(false);

  useEffect(() => {
    fetchAnalyticsFilters().then((res) => {
      setFilters(res);
      if (res.product_types.length > 0 && !res.product_types.includes(productType)) {
        setProductType(res.product_types[0]);
      }
    });
  }, []);

  useEffect(() => {
    let active = true;
    setLoading(true);
    fetchFairnessLab({
      product_type: productType,
      store_id: storeId || undefined,
      advisor_id: advisorId || undefined,
      metric,
    })
      .then((res) => {
        if (active) setLabData(res);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [productType, storeId, advisorId, metric]);

  const handleSimulate = async (e: React.FormEvent) => {
    e.preventDefault();
    const refVal = parseFloat(simRefPrice);
    if (Number.isNaN(refVal) || refVal <= 0) return;
    setSimLoading(true);
    try {
      const res = await simulateFairnessPrice({
        product_type: simProduct,
        reference_price: refVal,
        store_id: simStore || undefined,
        group_by: simGroupBy,
      });
      setSimResult(res);
    } finally {
      setSimLoading(false);
    }
  };

  const chartData =
    labData?.groups.map((g) => ({
      name: g.group_key,
      label: g.group_label,
      value:
        metric === "offer_rate"
          ? g.offer_rate
          : metric === "purchase_rate"
            ? g.purchase_rate_among_offered
            : g.median_comparable_pct_diff ?? 0,
      eligible: g.eligible_count,
      offered: g.offered_count,
      sufficient: g.sufficient_sample,
      ci: `${g.ci_low}% – ${g.ci_high}%`,
    })) || [];

  const availableAdvisors =
    filters?.advisors.filter((a) => !storeId || a.store_id === storeId) || [];

  return (
    <div className="space-y-8">
      <div>
        <p className="text-xs font-semibold uppercase tracking-widest text-lavender">
          Fairness Analytics &amp; What-If Lab
        </p>
        <h1 className="text-2xl font-semibold tracking-tight text-aubergine mt-1">
          Comparable-Group Parity &amp; Reference Price Simulator
        </h1>
        <p className="text-xs text-lavender mt-1">
          Evaluates non-sensitive business cohorts controlling for product eligibility, coverage tier, contract duration, and policy version.
        </p>
      </div>

      {/* Controls */}
      <div className="bg-white rounded-xl border border-aubergine/10 p-5 shadow-sm grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div>
          <label className="block text-xs font-medium text-aubergine mb-1">Product Category</label>
          <select
            value={productType}
            onChange={(e) => setProductType(e.target.value)}
            className="w-full rounded-lg border border-aubergine/20 px-3 py-2 text-xs text-aubergine bg-white"
          >
            {(filters?.product_types || ["Extended Warranty", "GAP Insurance"]).map((p) => (
              <option key={p} value={p}>
                {p}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="block text-xs font-medium text-aubergine mb-1">Store Scope</label>
          <select
            value={storeId}
            onChange={(e) => {
              setStoreId(e.target.value);
              setAdvisorId("");
            }}
            className="w-full rounded-lg border border-aubergine/20 px-3 py-2 text-xs text-aubergine bg-white"
          >
            <option value="">All Stores (Network)</option>
            {filters?.stores.map((s) => (
              <option key={s.store_id} value={s.store_id}>
                {s.store_name} ({s.store_id})
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="block text-xs font-medium text-aubergine mb-1">Advisor Scope</label>
          <select
            value={advisorId}
            onChange={(e) => setAdvisorId(e.target.value)}
            className="w-full rounded-lg border border-aubergine/20 px-3 py-2 text-xs text-aubergine bg-white"
          >
            <option value="">All Advisors</option>
            {availableAdvisors.map((a) => (
              <option key={a.advisor_id} value={a.advisor_id}>
                {a.advisor_name} ({a.advisor_id})
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="block text-xs font-medium text-aubergine mb-1">Analysis Metric</label>
          <select
            value={metric}
            onChange={(e) => setMetric(e.target.value as any)}
            className="w-full rounded-lg border border-aubergine/20 px-3 py-2 text-xs text-aubergine bg-white"
          >
            <option value="offer_rate">Offer Rate (% of Eligible)</option>
            <option value="purchase_rate">Purchase Rate (% of Offered)</option>
            <option value="pricing">Comparable Price Residual (%)</option>
          </select>
        </div>
      </div>

      {/* Interactive Chart + Analytical Interpretation */}
      <div className="bg-white rounded-xl border border-aubergine/10 p-6 shadow-sm space-y-5">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-2">
          <div>
            <h2 className="text-base font-semibold text-aubergine flex items-center gap-2">
              <Scale className="w-4 h-4 text-mauve" />
              {metric === "offer_rate"
                ? "Eligible Offer-Rate Comparison"
                : metric === "purchase_rate"
                  ? "Purchase Conversion Among Offered Products"
                  : "Comparable Pricing Deviation From Controlled Median (%)"}
            </h2>
            <p className="text-xs text-lavender mt-0.5">
              Grouped by {labData?.group_by?.replace("_", " ") || "store"} • Minimum sample safeguard:{" "}
              <strong className="text-aubergine">n ≥ {labData?.min_sample_size || 15}</strong>
            </p>
          </div>
        </div>

        {loading ? (
          <div className="h-64 flex items-center justify-center text-sm text-lavender">
            Computing fairness comparisons...
          </div>
        ) : (
          <>
            <div className="h-72 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={chartData} margin={{ top: 10, right: 16, left: -8, bottom: 8 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E5DCE0" />
                  <XAxis dataKey="name" tick={{ fontSize: 11, fill: "#302238" }} />
                  <YAxis tick={{ fontSize: 11, fill: "#82758C" }} />
                  <Tooltip
                    formatter={(val: any) =>
                      metric === "pricing" ? `${Number(val).toFixed(2)}%` : `${Number(val).toFixed(1)}%`
                    }
                    contentStyle={{
                      backgroundColor: "#FFFFFF",
                      borderColor: "#E8CDAA",
                      borderRadius: "8px",
                      fontSize: "12px",
                    }}
                  />
                  <Bar dataKey="value" name={metric.replace("_", " ")} radius={[6, 6, 0, 0]}>
                    {chartData.map((entry, idx) => (
                      <Cell
                        key={idx}
                        fill={!entry.sufficient ? "#B68AA5" : entry.value < 0 ? "#D9826B" : "#302238"}
                      />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>

            {/* Written Interpretation (Always Accompanies Charts) */}
            {labData?.interpretation && (
              <div className="rounded-xl bg-porcelain/70 border border-champagne px-4 py-3.5 flex items-start gap-3">
                <Info className="w-4 h-4 text-aubergine shrink-0 mt-0.5" />
                <div className="text-xs text-aubergine leading-relaxed">
                  <strong className="font-semibold">Statistical Interpretation: </strong>
                  {labData.interpretation}
                </div>
              </div>
            )}

            {/* Small Sample Safeguard Notices */}
            {labData && labData.small_sample_notices.length > 0 && (
              <div className="rounded-xl bg-mauve/10 border border-mauve/35 px-4 py-3 space-y-1.5">
                <div className="flex items-center gap-2 text-xs font-semibold text-aubergine">
                  <AlertCircle className="w-4 h-4 text-mauve" />
                  Small-Sample Safeguards Active
                </div>
                {labData.small_sample_notices.map((n, i) => (
                  <p key={i} className="text-xs text-lavender">
                    {n.message}
                  </p>
                ))}
              </div>
            )}

            {/* Group Breakdown Table */}
            <div className="overflow-x-auto pt-2">
              <table className="w-full text-left border-collapse text-xs">
                <thead>
                  <tr className="border-b border-aubergine/15 text-lavender">
                    <th className="py-2 pr-4 font-semibold">Group</th>
                    <th className="py-2 px-3 font-semibold text-right">Eligible (n)</th>
                    <th className="py-2 px-3 font-semibold text-right">Offered</th>
                    <th className="py-2 px-3 font-semibold text-right">Declined</th>
                    <th className="py-2 px-3 font-semibold text-right">Ineligible</th>
                    <th className="py-2 px-3 font-semibold text-right">Offer Rate</th>
                    <th className="py-2 px-3 font-semibold text-right">Purchase Rate</th>
                    <th className="py-2 pl-3 font-semibold text-right">95% CI</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-aubergine/10 tabular-nums">
                  {labData?.groups.map((g) => (
                    <tr key={g.group_key} className="hover:bg-porcelain/35">
                      <td className="py-2.5 pr-4 font-medium text-aubergine">
                        {g.group_label}
                        {!g.sufficient_sample && (
                          <span className="ml-2 text-[10px] px-1.5 py-0.5 rounded bg-mauve/20 text-aubergine">
                            Small n
                          </span>
                        )}
                      </td>
                      <td className="py-2.5 px-3 text-right">{g.eligible_count}</td>
                      <td className="py-2.5 px-3 text-right">{g.offered_count}</td>
                      <td className="py-2.5 px-3 text-right">{g.declined_count}</td>
                      <td className="py-2.5 px-3 text-right">{g.ineligible_count}</td>
                      <td className="py-2.5 px-3 text-right font-semibold">{g.offer_rate.toFixed(1)}%</td>
                      <td className="py-2.5 px-3 text-right">{g.purchase_rate_among_offered.toFixed(1)}%</td>
                      <td className="py-2.5 pl-3 text-right text-lavender">
                        {g.ci_low.toFixed(1)}%–{g.ci_high.toFixed(1)}%
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        )}
      </div>

      {/* Fairness What-If Simulator */}
      <section className="bg-white rounded-xl border border-aubergine/15 p-6 shadow-sm space-y-5">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-2">
          <div>
            <h2 className="text-base font-semibold text-aubergine flex items-center gap-2">
              <SlidersHorizontal className="w-4 h-4 text-terracotta" />
              Fairness What-If Simulator
            </h2>
            <p className="text-xs text-lavender mt-0.5">
              Hypothetical policy explorer: observe how applying a standardized reference price affects historical comparable dispersion
            </p>
          </div>
          <span className="inline-flex items-center px-2.5 py-1 rounded-full text-[11px] font-semibold bg-champagne/50 text-aubergine border border-champagne">
            Hypothetical Simulation Only
          </span>
        </div>

        <form onSubmit={handleSimulate} className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3 items-end">
          <div>
            <label className="block text-xs font-medium text-aubergine mb-1">Product</label>
            <select
              value={simProduct}
              onChange={(e) => setSimProduct(e.target.value)}
              className="w-full rounded-lg border border-aubergine/20 px-3 py-2 text-xs text-aubergine bg-white"
            >
              {(filters?.product_types || ["GAP Insurance", "Extended Warranty"]).map((p) => (
                <option key={p} value={p}>
                  {p}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-medium text-aubergine mb-1">Store Filter</label>
            <select
              value={simStore}
              onChange={(e) => setSimStore(e.target.value)}
              className="w-full rounded-lg border border-aubergine/20 px-3 py-2 text-xs text-aubergine bg-white"
            >
              <option value="">All Stores</option>
              {filters?.stores.map((s) => (
                <option key={s.store_id} value={s.store_id}>
                  {s.store_id} ({s.state})
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-medium text-aubergine mb-1">Compare By</label>
            <select
              value={simGroupBy}
              onChange={(e) => setSimGroupBy(e.target.value as any)}
              className="w-full rounded-lg border border-aubergine/20 px-3 py-2 text-xs text-aubergine bg-white"
            >
              <option value="advisor_id">Advisor</option>
              <option value="store_id">Store</option>
              <option value="customer_segment">Customer Segment</option>
            </select>
          </div>

          <div>
            <label className="block text-xs font-medium text-aubergine mb-1">
              Hypothetical Reference Price ($)
            </label>
            <input
              type="number"
              min="50"
              step="10"
              value={simRefPrice}
              onChange={(e) => setSimRefPrice(e.target.value)}
              className="w-full rounded-lg border border-aubergine/20 px-3 py-2 text-xs text-aubergine tabular-nums"
            />
          </div>

          <button
            type="submit"
            disabled={simLoading}
            className="inline-flex items-center justify-center gap-2 rounded-lg bg-aubergine text-champagne font-semibold text-xs py-2.5 px-4 hover:bg-aubergine/90 disabled:opacity-60"
          >
            <Play className="w-3.5 h-3.5" />
            {simLoading ? "Simulating..." : "Run Simulation"}
          </button>
        </form>

        {simResult && (
          <div className="space-y-4 pt-2 border-t border-aubergine/10">
            <div className="rounded-lg bg-terracotta/10 border border-terracotta/30 px-4 py-2.5 text-xs text-[#9C3D28]">
              {simResult.disclaimer}
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-4 gap-3 text-xs">
              <div className="rounded-lg bg-porcelain/60 p-3.5">
                <div className="text-lavender">Comparable Transactions</div>
                <div className="text-lg font-semibold text-aubergine tabular-nums mt-0.5">
                  {simResult.comparable_count}
                </div>
              </div>
              <div className="rounded-lg bg-porcelain/60 p-3.5">
                <div className="text-lavender">Before Overall Median</div>
                <div className="text-lg font-semibold text-aubergine tabular-nums mt-0.5">
                  ${simResult.before_overall_median.toFixed(2)}
                </div>
              </div>
              <div className="rounded-lg bg-porcelain/60 p-3.5">
                <div className="text-lavender">Before Max Group Spread</div>
                <div className="text-lg font-semibold text-terracotta tabular-nums mt-0.5">
                  {simResult.before_max_group_gap_pct.toFixed(1)}%
                </div>
              </div>
              <div className="rounded-lg bg-aubergine text-white p-3.5">
                <div className="text-white/70">After Reference Price (${simResult.reference_price.toFixed(2)})</div>
                <div className="text-lg font-semibold text-champagne tabular-nums mt-0.5">
                  {simResult.after_max_group_gap_pct.toFixed(1)}% spread
                </div>
              </div>
            </div>

            {simResult.groups.length > 0 && (
              <div className="h-64 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={simResult.groups} margin={{ top: 8, right: 16, left: 0, bottom: 4 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E5DCE0" />
                    <XAxis dataKey="group_key" tick={{ fontSize: 11, fill: "#302238" }} />
                    <YAxis tick={{ fontSize: 11, fill: "#82758C" }} />
                    <Tooltip
                      formatter={(v: any) => `$${Number(v).toFixed(2)}`}
                      contentStyle={{
                        backgroundColor: "#FFFFFF",
                        borderColor: "#E8CDAA",
                        borderRadius: "8px",
                        fontSize: "12px",
                      }}
                    />
                    <Legend wrapperStyle={{ fontSize: "12px" }} />
                    <Bar dataKey="before_median_price" name="Observed Group Median ($)" fill="#D9826B" radius={[4, 4, 0, 0]} />
                    <Bar dataKey="after_simulated_price" name="Simulated Reference ($)" fill="#302238" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            )}
          </div>
        )}
      </section>
    </div>
  );
}
