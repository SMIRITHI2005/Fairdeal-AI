"""Fairness Analytics Engine & What-If Reference Price Simulator for FairDeal AI.

Analyses offer-rate consistency, purchase-outcome parity, and comparable-group
pricing differences using approved non-sensitive business groupings only.
Enforces minimum sample-size safeguards and statistical significance testing.
"""

from __future__ import annotations

import math
from collections import defaultdict
from typing import Any

import numpy as np
import pandas as pd
from scipy import stats
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.engines.explanation_engine import build_fairness_narrative
from app.engines.risk_engine import assess_risk
from app.models.dealership import (
    Advisor,
    Customer,
    DealershipPolicy,
    Store,
    Transaction,
    TransactionProduct,
)

ENGINE_SOURCE = "Fairness Analytics"


def wilson_ci(successes: int, total: int, z: float = 1.96) -> tuple[float, float]:
    """Compute 95% Wilson score confidence interval (percentage 0-100)."""
    if total <= 0:
        return 0.0, 0.0
    p = successes / total
    denom = 1.0 + (z * z) / total
    center = (p + (z * z) / (2.0 * total)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + (z * z) / (4.0 * total)) / total)) / denom
    return round(max(0.0, (center - half) * 100.0), 2), round(
        min(100.0, (center + half) * 100.0), 2
    )


def _categorical_p_value(a_succ: int, a_tot: int, b_succ: int, b_tot: int) -> tuple[float, str]:
    """Choose Fisher's exact or Chi-square test depending on expected cell counts."""
    a_fail = max(0, a_tot - a_succ)
    b_fail = max(0, b_tot - b_succ)
    table = np.array([[a_succ, a_fail], [b_succ, b_fail]])
    if (table == 0).all():
        return 1.0, "No variation"
    try:
        _, p_chi, _, expected = stats.chi2_contingency(table, correction=True)
        if (expected < 5).any():
            _, p_fisher = stats.fisher_exact(table)
            return float(p_fisher), "Fisher's exact test"
        return float(p_chi), "Chi-square test"
    except ValueError:
        _, p_fisher = stats.fisher_exact(table)
        return float(p_fisher), "Fisher's exact test"


def _load_fairness_dataframe(db: Session) -> pd.DataFrame:
    txns = db.scalars(select(Transaction)).all()
    tps = db.scalars(select(TransactionProduct)).all()
    custs = {c.customer_id: c for c in db.scalars(select(Customer)).all()}
    advisors = {a.advisor_id: a for a in db.scalars(select(Advisor)).all()}
    stores = {s.store_id: s for s in db.scalars(select(Store)).all()}
    policies = db.scalars(select(DealershipPolicy)).all()

    if not txns or not tps:
        return pd.DataFrame()

    pol_lookup: dict[tuple[str, str], list[DealershipPolicy]] = defaultdict(list)
    for pol in policies:
        pol_lookup[(pol.store_id, pol.product_type)].append(pol)

    txn_rows = []
    for t in txns:
        c = custs.get(t.customer_id)
        adv = advisors.get(t.advisor_id)
        st = stores.get(t.store_id)
        txn_rows.append(
            {
                "transaction_id": t.transaction_id,
                "transaction_date": t.transaction_date,
                "store_id": t.store_id,
                "store_name": st.store_name if st else t.store_id,
                "advisor_id": t.advisor_id,
                "advisor_name": adv.advisor_name if adv else t.advisor_id,
                "customer_segment": c.customer_segment if c else "Unknown",
                "vehicle_category": t.vehicle_category,
                "vehicle_condition": t.vehicle_condition,
                "financing_type": t.financing_type,
                "loan_term_months": t.loan_term_months,
            }
        )
    txn_df = pd.DataFrame(txn_rows)

    tp_df = pd.DataFrame(
        [
            {
                "transaction_product_id": tp.transaction_product_id,
                "transaction_id": tp.transaction_id,
                "product_type": tp.product_type,
                "product_offered": tp.product_offered,
                "product_purchased": tp.product_purchased,
                "product_declined": tp.product_declined,
                "product_not_offered": tp.product_not_offered,
                "eligibility_status": tp.eligibility_status,
                "product_price": tp.product_price,
                "coverage_level": tp.coverage_level,
                "coverage_term_months": tp.coverage_term_months,
            }
            for tp in tps
        ]
    )

    df = tp_df.merge(txn_df, on="transaction_id", how="inner")

    def _pol_ver(row) -> str:
        for pol in pol_lookup.get((row["store_id"], row["product_type"]), []):
            if pol.effective_from <= row["transaction_date"] <= pol.effective_to:
                return pol.policy_version
        return "v1.0"

    df["policy_version"] = df.apply(_pol_ver, axis=1)

    # Compute comparable group median price controlling for product_type, coverage_level, term, policy_version
    priced_mask = df["product_offered"] & df["product_price"].notna()
    if priced_mask.any():
        grp_meds = (
            df.loc[priced_mask]
            .groupby(["product_type", "coverage_level", "coverage_term_months", "policy_version"])["product_price"]
            .median()
            .rename("comparable_median_price")
            .reset_index()
        )
        df = df.merge(
            grp_meds,
            on=["product_type", "coverage_level", "coverage_term_months", "policy_version"],
            how="left",
        )
        df["price_pct_diff"] = np.where(
            df["product_price"].notna() & df["comparable_median_price"].notna() & (df["comparable_median_price"] > 0),
            ((df["product_price"] - df["comparable_median_price"]) / df["comparable_median_price"]) * 100.0,
            np.nan,
        )
    else:
        df["comparable_median_price"] = np.nan
        df["price_pct_diff"] = np.nan

    return df


def run_fairness_engine(db: Session, min_sample_size: int | None = None) -> list[dict[str, Any]]:
    """Run controlled comparable-group fairness tests and return explainable findings."""
    min_n = min_sample_size or get_settings().min_fairness_sample_size
    df = _load_fairness_dataframe(db)
    if df.empty:
        return []

    findings: list[dict[str, Any]] = []
    elig_df = df[df["eligibility_status"] == "Eligible"].copy()

    # 1. Advisor-level Offer Rate Disparity across customer_segment on comparable Loan deals
    loan_elig = elig_df[elig_df["financing_type"] == "Loan"]
    for (adv_id, ptype), g in loan_elig.groupby(["advisor_id", "product_type"]):
        seg_stats = (
            g.groupby("customer_segment")["product_offered"]
            .agg(total="count", offered="sum")
            .reset_index()
        )
        valid_segs = seg_stats[seg_stats["total"] >= min_n]
        if len(valid_segs) < 2:
            continue

        valid_segs = valid_segs.assign(rate=100.0 * valid_segs["offered"] / valid_segs["total"])
        low_row = valid_segs.sort_values("rate").iloc[0]
        high_row = valid_segs.sort_values("rate", ascending=False).iloc[0]
        pp_diff = float(high_row["rate"] - low_row["rate"])
        if pp_diff < 22.0:
            continue

        p_val, test_name = _categorical_p_value(
            int(low_row["offered"]),
            int(low_row["total"]),
            int(high_row["offered"]),
            int(high_row["total"]),
        )
        if p_val > 0.05:
            continue

        adv_name = str(g["advisor_name"].iloc[0])
        sid = str(g["store_id"].iloc[0])
        ci_low = wilson_ci(int(low_row["offered"]), int(low_row["total"]))
        ci_high = wilson_ci(int(high_row["offered"]), int(high_row["total"]))

        risk = assess_risk(
            category="Fairness",
            rule_or_method="Offer Rate Disparity",
            base_severity="High" if pp_diff >= 35.0 else "Medium",
            evidence_strength=0.95,
            magnitude_bonus=min(8.0, pp_diff / 8.0),
        )
        narrative = build_fairness_narrative(
            metric_name="Offer Rate",
            subject_label=f"{adv_name} ({adv_id}, {sid}) — {ptype}",
            group_a=str(low_row["customer_segment"]),
            group_b=str(high_row["customer_segment"]),
            n_a=int(low_row["total"]),
            n_b=int(high_row["total"]),
            observed_diff_str=f"{pp_diff:.1f} pp ({low_row['rate']:.1f}% vs {high_row['rate']:.1f}%)",
            stat_summary=f"{test_name}, p={p_val:.4f}",
            controlled_factors=f"eligibility='Eligible', financing='Loan', product='{ptype}', advisor='{adv_id}'",
            recommended_action="Review F&I menu presentation logs and customer waiver records across comparable Loan deals.",
        )
        findings.append(
            {
                "fingerprint": f"fairness:offer_rate:{adv_id}:{ptype}",
                "engine_source": ENGINE_SOURCE,
                "category": "Fairness",
                "rule_or_method": f"Offer Rate Parity ({test_name})",
                "severity": risk.severity,
                "risk_score": risk.risk_score,
                "risk_rationale": risk.risk_rationale,
                "finding_classification": risk.finding_classification,
                "title": narrative.title,
                "summary": narrative.summary,
                "what_happened": narrative.what_happened,
                "why_flagged": narrative.why_flagged,
                "comparable_group": narrative.comparable_group,
                "recommended_action": narrative.recommended_action,
                "transaction_id": None,
                "transaction_product_id": None,
                "store_id": sid,
                "advisor_id": adv_id,
                "product_type": ptype,
                "event_date": None,
                "evidence_items": [
                    {
                        "evidence_type": "Offer Rate Comparison",
                        "label": f"{low_row['customer_segment']} vs {high_row['customer_segment']}",
                        "expected_value": f"Comparable offer rate (~{high_row['rate']:.1f}%, 95% CI {ci_high[0]}-{ci_high[1]}%)",
                        "actual_value": f"{low_row['rate']:.1f}% (95% CI {ci_low[0]}-{ci_low[1]}%)",
                        "metric_value": f"-{pp_diff:.1f} pp (p={p_val:.4f})",
                        "comparison_baseline": f"n={int(low_row['total'])} vs n={int(high_row['total'])}",
                    }
                ],
            }
        )

    # 2. Purchase Outcome Parity among Offered Products (cautious, never blames advisor automatically)
    offered_loan_elig = loan_elig[loan_elig["product_offered"]]
    for (adv_id, ptype), g in offered_loan_elig.groupby(["advisor_id", "product_type"]):
        seg_stats = (
            g.groupby("customer_segment")["product_purchased"]
            .agg(offered="count", purchased="sum")
            .reset_index()
        )
        valid_segs = seg_stats[seg_stats["offered"] >= min_n]
        if len(valid_segs) < 2:
            continue

        valid_segs = valid_segs.assign(rate=100.0 * valid_segs["purchased"] / valid_segs["offered"])
        low_row = valid_segs.sort_values("rate").iloc[0]
        high_row = valid_segs.sort_values("rate", ascending=False).iloc[0]
        pp_diff = float(high_row["rate"] - low_row["rate"])
        if pp_diff < 28.0:
            continue

        p_val, test_name = _categorical_p_value(
            int(low_row["purchased"]),
            int(low_row["offered"]),
            int(high_row["purchased"]),
            int(high_row["offered"]),
        )
        if p_val > 0.005:
            continue

        adv_name = str(g["advisor_name"].iloc[0])
        sid = str(g["store_id"].iloc[0])
        risk = assess_risk(
            category="Fairness",
            rule_or_method="Purchase Outcome Disparity",
            base_severity="Medium",
            evidence_strength=0.85,
            magnitude_bonus=min(7.0, pp_diff / 10.0),
        )
        narrative = build_fairness_narrative(
            metric_name="Purchase Outcome Rate (Among Offered)",
            subject_label=f"{adv_name} ({adv_id}, {sid}) — {ptype}",
            group_a=str(low_row["customer_segment"]),
            group_b=str(high_row["customer_segment"]),
            n_a=int(low_row["offered"]),
            n_b=int(high_row["offered"]),
            observed_diff_str=f"{pp_diff:.1f} pp ({low_row['rate']:.1f}% vs {high_row['rate']:.1f}%)",
            stat_summary=f"{test_name}, p={p_val:.4f}",
            controlled_factors=f"product_offered=True, eligibility='Eligible', financing='Loan', product='{ptype}'",
            recommended_action=(
                "Customer decline decisions do not prove misconduct; review pricing quotes, presentation "
                "quality, and disclosure timing for the compared deals."
            ),
        )
        findings.append(
            {
                "fingerprint": f"fairness:purchase_rate:{adv_id}:{ptype}",
                "engine_source": ENGINE_SOURCE,
                "category": "Fairness",
                "rule_or_method": f"Purchase Outcome Parity ({test_name})",
                "severity": risk.severity,
                "risk_score": risk.risk_score,
                "risk_rationale": risk.risk_rationale,
                "finding_classification": risk.finding_classification,
                "title": narrative.title,
                "summary": narrative.summary,
                "what_happened": narrative.what_happened,
                "why_flagged": narrative.why_flagged,
                "comparable_group": narrative.comparable_group,
                "recommended_action": narrative.recommended_action,
                "transaction_id": None,
                "transaction_product_id": None,
                "store_id": sid,
                "advisor_id": adv_id,
                "product_type": ptype,
                "event_date": None,
                "evidence_items": [
                    {
                        "evidence_type": "Purchase Conversion Comparison",
                        "label": f"{low_row['customer_segment']} vs {high_row['customer_segment']}",
                        "expected_value": f"Comparable conversion (~{high_row['rate']:.1f}%)",
                        "actual_value": f"{low_row['rate']:.1f}%",
                        "metric_value": f"{pp_diff:.1f} pp (p={p_val:.4f})",
                        "comparison_baseline": f"n_offered={int(low_row['offered'])} vs n_offered={int(high_row['offered'])}",
                    }
                ],
            }
        )

    # 3. Comparable Pricing Parity across customer segments (controlled by product, coverage, term, policy)
    priced_elig = elig_df[elig_df["product_offered"] & elig_df["price_pct_diff"].notna()].copy()
    for (adv_id, ptype), g in priced_elig.groupby(["advisor_id", "product_type"]):
        seg_meds = (
            g.groupby("customer_segment")["price_pct_diff"]
            .agg(count="count", median="median")
            .reset_index()
        )
        valid_segs = seg_meds[seg_meds["count"] >= min_n]
        if len(valid_segs) < 2:
            continue

        low_row = valid_segs.sort_values("median").iloc[0]
        high_row = valid_segs.sort_values("median", ascending=False).iloc[0]
        gap_pp = float(high_row["median"] - low_row["median"])
        if gap_pp < 12.0:
            continue

        vals_a = g.loc[g["customer_segment"] == low_row["customer_segment"], "price_pct_diff"].to_numpy()
        vals_b = g.loc[g["customer_segment"] == high_row["customer_segment"], "price_pct_diff"].to_numpy()
        _, p_val = stats.mannwhitneyu(vals_a, vals_b, alternative="two-sided")
        if float(p_val) > 0.01:
            continue

        adv_name = str(g["advisor_name"].iloc[0])
        sid = str(g["store_id"].iloc[0])
        risk = assess_risk(
            category="Fairness",
            rule_or_method="Comparable Pricing Disparity",
            base_severity="High" if gap_pp >= 18.0 else "Medium",
            evidence_strength=0.95,
            magnitude_bonus=min(8.0, gap_pp / 4.0),
        )
        narrative = build_fairness_narrative(
            metric_name="Comparable Price Residual",
            subject_label=f"{adv_name} ({adv_id}, {sid}) — {ptype}",
            group_a=str(high_row["customer_segment"]),
            group_b=str(low_row["customer_segment"]),
            n_a=int(high_row["count"]),
            n_b=int(low_row["count"]),
            observed_diff_str=f"{gap_pp:.1f} pp ({high_row['median']:+.1f}% vs {low_row['median']:+.1f}% from group median)",
            stat_summary=f"Mann-Whitney U test, p={float(p_val):.4f}",
            controlled_factors="product_type, coverage_level, coverage_term_months, policy_version",
            recommended_action="Audit comparable price worksheets and discount approvals across customer segments.",
        )
        findings.append(
            {
                "fingerprint": f"fairness:pricing_seg:{adv_id}:{ptype}",
                "engine_source": ENGINE_SOURCE,
                "category": "Fairness",
                "rule_or_method": "Comparable Price Parity (Mann-Whitney U)",
                "severity": risk.severity,
                "risk_score": risk.risk_score,
                "risk_rationale": risk.risk_rationale,
                "finding_classification": risk.finding_classification,
                "title": narrative.title,
                "summary": narrative.summary,
                "what_happened": narrative.what_happened,
                "why_flagged": narrative.why_flagged,
                "comparable_group": narrative.comparable_group,
                "recommended_action": narrative.recommended_action,
                "transaction_id": None,
                "transaction_product_id": None,
                "store_id": sid,
                "advisor_id": adv_id,
                "product_type": ptype,
                "event_date": None,
                "evidence_items": [
                    {
                        "evidence_type": "Comparable Price Median Gap",
                        "label": f"{high_row['customer_segment']} vs {low_row['customer_segment']}",
                        "expected_value": f"Residual ~{low_row['median']:+.1f}% vs comparable median",
                        "actual_value": f"Residual {high_row['median']:+.1f}% vs comparable median",
                        "metric_value": f"{gap_pp:.1f} pp (p={float(p_val):.4f})",
                        "comparison_baseline": f"n={int(high_row['count'])} vs n={int(low_row['count'])}",
                    }
                ],
            }
        )

    # 4. Intra-Store Advisor Comparable Price Differences
    for (sid, ptype), g in priced_elig.groupby(["store_id", "product_type"]):
        adv_stats = (
            g.groupby(["advisor_id", "advisor_name"])["price_pct_diff"]
            .agg(count="count", median="median")
            .reset_index()
        )
        valid_adv = adv_stats[adv_stats["count"] >= min_n]
        if len(valid_adv) < 2:
            continue
        low_row = valid_adv.sort_values("median").iloc[0]
        high_row = valid_adv.sort_values("median", ascending=False).iloc[0]
        gap_pp = float(high_row["median"] - low_row["median"])
        if gap_pp < 14.0:
            continue

        vals_a = g.loc[g["advisor_id"] == low_row["advisor_id"], "price_pct_diff"].to_numpy()
        vals_b = g.loc[g["advisor_id"] == high_row["advisor_id"], "price_pct_diff"].to_numpy()
        _, p_val = stats.mannwhitneyu(vals_a, vals_b, alternative="two-sided")
        if float(p_val) > 0.01:
            continue

        risk = assess_risk(
            category="Fairness",
            rule_or_method="Intra-Store Advisor Pricing Disparity",
            base_severity="Medium",
            evidence_strength=0.95,
            magnitude_bonus=min(7.0, gap_pp / 4.0),
        )
        narrative = build_fairness_narrative(
            metric_name="Intra-Store Advisor Pricing",
            subject_label=f"{sid} — {ptype}",
            group_a=f"{high_row['advisor_name']} ({high_row['advisor_id']})",
            group_b=f"{low_row['advisor_name']} ({low_row['advisor_id']})",
            n_a=int(high_row["count"]),
            n_b=int(low_row["count"]),
            observed_diff_str=f"{gap_pp:.1f} pp ({high_row['median']:+.1f}% vs {low_row['median']:+.1f}% from comparable median)",
            stat_summary=f"Mann-Whitney U test, p={float(p_val):.4f}",
            controlled_factors=f"store_id='{sid}', product_type='{ptype}', coverage_level, coverage_term_months, policy_version",
            recommended_action="Align advisor F&I quoting guidance within the store and review exception markups.",
        )
        findings.append(
            {
                "fingerprint": f"fairness:intra_store:{sid}:{ptype}",
                "engine_source": ENGINE_SOURCE,
                "category": "Fairness",
                "rule_or_method": "Intra-Store Advisor Price Comparison",
                "severity": risk.severity,
                "risk_score": risk.risk_score,
                "risk_rationale": risk.risk_rationale,
                "finding_classification": risk.finding_classification,
                "title": narrative.title,
                "summary": narrative.summary,
                "what_happened": narrative.what_happened,
                "why_flagged": narrative.why_flagged,
                "comparable_group": narrative.comparable_group,
                "recommended_action": narrative.recommended_action,
                "transaction_id": None,
                "transaction_product_id": None,
                "store_id": sid,
                "advisor_id": str(high_row["advisor_id"]),
                "product_type": ptype,
                "event_date": None,
                "evidence_items": [
                    {
                        "evidence_type": "Intra-Store Advisor Gap",
                        "label": f"{high_row['advisor_id']} vs {low_row['advisor_id']} ({sid})",
                        "expected_value": f"{low_row['advisor_id']} median residual {low_row['median']:+.1f}%",
                        "actual_value": f"{high_row['advisor_id']} median residual {high_row['median']:+.1f}%",
                        "metric_value": f"{gap_pp:.1f} pp (p={float(p_val):.4f})",
                        "comparison_baseline": f"n={int(high_row['count'])} vs n={int(low_row['count'])}",
                    }
                ],
            }
        )

    # 5. Inter-Store Comparable Price Differences
    for ptype, g in priced_elig.groupby("product_type"):
        st_stats = (
            g.groupby(["store_id", "store_name"])["price_pct_diff"]
            .agg(count="count", median="median")
            .reset_index()
        )
        valid_st = st_stats[st_stats["count"] >= min_n]
        if len(valid_st) < 2:
            continue
        low_row = valid_st.sort_values("median").iloc[0]
        high_row = valid_st.sort_values("median", ascending=False).iloc[0]
        gap_pp = float(high_row["median"] - low_row["median"])
        if gap_pp < 12.0:
            continue

        vals_a = g.loc[g["store_id"] == low_row["store_id"], "price_pct_diff"].to_numpy()
        vals_b = g.loc[g["store_id"] == high_row["store_id"], "price_pct_diff"].to_numpy()
        _, p_val = stats.mannwhitneyu(vals_a, vals_b, alternative="two-sided")
        if float(p_val) > 0.01:
            continue

        risk = assess_risk(
            category="Fairness",
            rule_or_method="Inter-Store Pricing Disparity",
            base_severity="Medium",
            evidence_strength=0.95,
            magnitude_bonus=min(6.0, gap_pp / 4.0),
        )
        narrative = build_fairness_narrative(
            metric_name="Cross-Store Comparable Pricing",
            subject_label=ptype,
            group_a=f"{high_row['store_name']} ({high_row['store_id']})",
            group_b=f"{low_row['store_name']} ({low_row['store_id']})",
            n_a=int(high_row["count"]),
            n_b=int(low_row["count"]),
            observed_diff_str=f"{gap_pp:.1f} pp ({high_row['median']:+.1f}% vs {low_row['median']:+.1f}% from comparable median)",
            stat_summary=f"Mann-Whitney U test, p={float(p_val):.4f}",
            controlled_factors=f"product_type='{ptype}', coverage_level, coverage_term_months, policy_version",
            recommended_action="Compare store menu pricing policies and regional cost schedules across sibling dealerships.",
        )
        findings.append(
            {
                "fingerprint": f"fairness:inter_store:{ptype}",
                "engine_source": ENGINE_SOURCE,
                "category": "Fairness",
                "rule_or_method": "Cross-Store Comparable Pricing",
                "severity": risk.severity,
                "risk_score": risk.risk_score,
                "risk_rationale": risk.risk_rationale,
                "finding_classification": risk.finding_classification,
                "title": narrative.title,
                "summary": narrative.summary,
                "what_happened": narrative.what_happened,
                "why_flagged": narrative.why_flagged,
                "comparable_group": narrative.comparable_group,
                "recommended_action": narrative.recommended_action,
                "transaction_id": None,
                "transaction_product_id": None,
                "store_id": str(high_row["store_id"]),
                "advisor_id": None,
                "product_type": ptype,
                "event_date": None,
                "evidence_items": [
                    {
                        "evidence_type": "Cross-Store Comparison",
                        "label": f"{high_row['store_id']} vs {low_row['store_id']}",
                        "expected_value": f"{low_row['store_id']} residual {low_row['median']:+.1f}%",
                        "actual_value": f"{high_row['store_id']} residual {high_row['median']:+.1f}%",
                        "metric_value": f"{gap_pp:.1f} pp (p={float(p_val):.4f})",
                        "comparison_baseline": f"n={int(high_row['count'])} vs n={int(low_row['count'])}",
                    }
                ],
            }
        )

    return findings


def get_fairness_lab_analysis(
    db: Session,
    product_type: str = "Extended Warranty",
    store_id: str | None = None,
    advisor_id: str | None = None,
    metric: str = "offer_rate",
    min_sample_size: int | None = None,
) -> dict[str, Any]:
    """Build interactive Fairness Lab data with statistical confidence & plain-English interpretation."""
    min_n = min_sample_size or get_settings().min_fairness_sample_size
    df = _load_fairness_dataframe(db)
    if df.empty:
        return {
            "product_type": product_type,
            "metric": metric,
            "min_sample_size": min_n,
            "groups": [],
            "pricing_groups": [],
            "small_sample_notices": [],
            "interpretation": "No transaction records are available yet. Import the dataset first.",
        }

    sub = df[df["product_type"] == product_type].copy()
    if store_id:
        sub = sub[sub["store_id"] == store_id]
    if advisor_id:
        sub = sub[sub["advisor_id"] == advisor_id]

    elig = sub[sub["eligibility_status"] == "Eligible"].copy()

    # Determine grouping dimension: if advisor_id is chosen, compare across customer_segment;
    # if store_id is chosen, compare across advisor_id; otherwise compare across store_id + advisor_id
    if advisor_id:
        group_col = "customer_segment"
    elif store_id:
        group_col = "advisor_id"
    else:
        group_col = "store_id"

    outcome_rows: list[dict[str, Any]] = []
    small_sample_notices: list[dict[str, Any]] = []

    for gval, g in sub.groupby(group_col):
        total_eval = len(g)
        elig_g = g[g["eligibility_status"] == "Eligible"]
        elig_cnt = len(elig_g)
        offered_cnt = int(elig_g["product_offered"].sum())
        purch_cnt = int(elig_g["product_purchased"].sum())
        declined_cnt = int(elig_g["product_declined"].sum())
        not_offered_elig_cnt = int(elig_g["product_not_offered"].sum())
        inelig_cnt = int((g["eligibility_status"] == "Ineligible").sum())

        offer_rate = round(100.0 * offered_cnt / elig_cnt, 2) if elig_cnt > 0 else 0.0
        purch_rate_offered = round(100.0 * purch_cnt / offered_cnt, 2) if offered_cnt > 0 else 0.0
        ci_low, ci_high = wilson_ci(offered_cnt if metric == "offer_rate" else purch_cnt, elig_cnt if metric == "offer_rate" else offered_cnt)

        priced_g = elig_g[elig_g["product_offered"] & elig_g["product_price"].notna()]
        med_price = round(float(priced_g["product_price"].median()), 2) if not priced_g.empty else None
        med_pct_diff = round(float(priced_g["price_pct_diff"].median()), 2) if priced_g["price_pct_diff"].notna().any() else None

        is_small = elig_cnt < min_n
        label = str(gval)
        if group_col == "advisor_id" and not g.empty:
            label = f"{g['advisor_name'].iloc[0]} ({gval})"
        elif group_col == "store_id" and not g.empty:
            label = f"{g['store_name'].iloc[0]} ({gval})"

        row_item = {
            "group_key": str(gval),
            "group_label": label,
            "total_evaluated": total_eval,
            "eligible_count": elig_cnt,
            "ineligible_count": inelig_cnt,
            "offered_count": offered_cnt,
            "purchased_count": purch_cnt,
            "declined_count": declined_cnt,
            "not_offered_eligible_count": not_offered_elig_cnt,
            "offer_rate": offer_rate,
            "purchase_rate_among_offered": purch_rate_offered,
            "ci_low": ci_low,
            "ci_high": ci_high,
            "median_price": med_price,
            "median_comparable_pct_diff": med_pct_diff,
            "sufficient_sample": not is_small,
        }
        outcome_rows.append(row_item)
        if is_small:
            small_sample_notices.append(
                {
                    "group_label": label,
                    "sample_size": elig_cnt,
                    "minimum_required": min_n,
                    "message": f"Withheld statistical conclusion for {label} (n={elig_cnt} < {min_n} minimum).",
                }
            )

    # Also explicitly check rare vehicle/financing cell (STORE005 + EV/Hybrid + Lease) for safeguard transparency
    rare_cell = sub[
        (sub["store_id"] == "STORE005")
        & (sub["vehicle_category"] == "EV/Hybrid")
        & (sub["financing_type"] == "Lease")
    ]
    if 0 < len(rare_cell) < min_n:
        small_sample_notices.append(
            {
                "group_label": "STORE005 / EV/Hybrid / Lease",
                "sample_size": len(rare_cell),
                "minimum_required": min_n,
                "message": (
                    f"Small-sample safeguard active for STORE005 + EV/Hybrid + Lease (n={len(rare_cell)} < {min_n}): "
                    "conclusions withheld to prevent false-positive disparity claims."
                ),
            }
        )

    # Comparable pricing breakdown by coverage_level + coverage_term_months
    pricing_rows: list[dict[str, Any]] = []
    priced_elig = elig[elig["product_offered"] & elig["product_price"].notna()]
    if not priced_elig.empty:
        for (lvl, term), cg in priced_elig.groupby(["coverage_level", "coverage_term_months"]):
            net_med = float(cg["product_price"].median())
            for gval, gg in cg.groupby(group_col):
                cnt = len(gg)
                g_med = float(gg["product_price"].median())
                pct_diff = round(((g_med - net_med) / net_med) * 100.0, 2) if net_med > 0 else 0.0
                pricing_rows.append(
                    {
                        "group_key": str(gval),
                        "coverage_level": str(lvl),
                        "coverage_term_months": int(term),
                        "sample_size": cnt,
                        "group_median_price": round(g_med, 2),
                        "comparable_median_price": round(net_med, 2),
                        "pct_diff_from_comparable": pct_diff,
                        "sufficient_sample": cnt >= min_n,
                    }
                )

    # Generate real data-backed interpretation
    sufficient = [r for r in outcome_rows if r["sufficient_sample"]]
    if len(sufficient) >= 2:
        if metric == "offer_rate":
            sorted_g = sorted(sufficient, key=lambda x: x["offer_rate"])
            low_g, high_g = sorted_g[0], sorted_g[-1]
            spread = round(high_g["offer_rate"] - low_g["offer_rate"], 1)
            p_val, test_used = _categorical_p_value(
                low_g["offered_count"], low_g["eligible_count"],
                high_g["offered_count"], high_g["eligible_count"],
            )
            interpretation = (
                f"Across {len(sufficient)} sufficiently sized {group_col.replace('_', ' ')} groups for {product_type} "
                f"(eligible deals only), offer rates range from {low_g['offer_rate']:.1f}% ({low_g['group_label']}, n={low_g['eligible_count']}) "
                f"to {high_g['offer_rate']:.1f}% ({high_g['group_label']}, n={high_g['eligible_count']}), a {spread:.1f} percentage-point spread "
                f"({test_used}, p={p_val:.4f}). Declined offers are counted as offered rather than withheld."
            )
        elif metric == "purchase_rate":
            sorted_g = sorted(sufficient, key=lambda x: x["purchase_rate_among_offered"])
            low_g, high_g = sorted_g[0], sorted_g[-1]
            spread = round(high_g["purchase_rate_among_offered"] - low_g["purchase_rate_among_offered"], 1)
            interpretation = (
                f"Among offered eligible {product_type} evaluations, customer purchase conversion ranges from "
                f"{low_g['purchase_rate_among_offered']:.1f}% ({low_g['group_label']}, n={low_g['offered_count']}) to "
                f"{high_g['purchase_rate_among_offered']:.1f}% ({high_g['group_label']}, n={high_g['offered_count']}), "
                f"a {spread:.1f} pp difference. Purchase outcomes reflect customer choice and do not establish advisor unfairness alone."
            )
        else:
            valid_p = [r for r in sufficient if r["median_comparable_pct_diff"] is not None]
            if len(valid_p) >= 2:
                sorted_p = sorted(valid_p, key=lambda x: x["median_comparable_pct_diff"])
                low_p, high_p = sorted_p[0], sorted_p[-1]
                spread = round(high_p["median_comparable_pct_diff"] - low_p["median_comparable_pct_diff"], 1)
                interpretation = (
                    f"Controlling for coverage level, duration, and policy version on {product_type}, comparable price residuals "
                    f"range from {low_p['median_comparable_pct_diff']:+.1f}% ({low_p['group_label']}) to "
                    f"{high_p['median_comparable_pct_diff']:+.1f}% ({high_p['group_label']}), a {spread:.1f} pp spread."
                )
            else:
                interpretation = f"Insufficient priced records to compare median residuals for {product_type}."
    else:
        interpretation = (
            f"Fewer than two groups met the minimum sample threshold (n >= {min_n}) under current filters; "
            "statistical fairness conclusions are withheld."
        )

    return {
        "product_type": product_type,
        "store_id": store_id,
        "advisor_id": advisor_id,
        "metric": metric,
        "group_by": group_col,
        "min_sample_size": min_n,
        "groups": outcome_rows,
        "pricing_groups": pricing_rows,
        "small_sample_notices": small_sample_notices,
        "interpretation": interpretation,
    }


def simulate_fairness_reference_price(
    db: Session,
    product_type: str,
    reference_price: float,
    store_id: str | None = None,
    coverage_level: str | None = None,
    coverage_term_months: int | None = None,
    vehicle_category: str | None = None,
    financing_type: str | None = None,
    group_by: str = "advisor_id",
) -> dict[str, Any]:
    """
    Hypothetical What-If Simulator: apply a common standard reference price
    to comparable transactions and recompute before-vs-after price dispersion.
    """
    df = _load_fairness_dataframe(db)
    if df.empty:
        return {
            "is_hypothetical_simulation": True,
            "disclaimer": "Hypothetical simulation only; does not predict customer behavior or future dealership performance.",
            "comparable_count": 0,
            "groups": [],
        }

    sub = df[
        (df["product_type"] == product_type)
        & (df["eligibility_status"] == "Eligible")
        & df["product_offered"]
        & df["product_price"].notna()
    ].copy()

    if store_id:
        sub = sub[sub["store_id"] == store_id]
    if coverage_level:
        sub = sub[sub["coverage_level"] == coverage_level]
    if coverage_term_months is not None:
        sub = sub[sub["coverage_term_months"] == coverage_term_months]
    if vehicle_category:
        sub = sub[sub["vehicle_category"] == vehicle_category]
    if financing_type:
        sub = sub[sub["financing_type"] == financing_type]

    if sub.empty:
        return {
            "is_hypothetical_simulation": True,
            "disclaimer": "Hypothetical simulation only; does not predict customer behavior or future dealership performance.",
            "product_type": product_type,
            "reference_price": round(reference_price, 2),
            "comparable_count": 0,
            "before_overall_median": 0.0,
            "after_overall_median": round(reference_price, 2),
            "before_max_group_gap_pct": 0.0,
            "after_max_group_gap_pct": 0.0,
            "groups": [],
        }

    overall_median = float(sub["product_price"].median())
    group_col = group_by if group_by in ("advisor_id", "store_id", "customer_segment") else "advisor_id"

    before_medians: list[float] = []
    after_medians: list[float] = []
    group_results: list[dict[str, Any]] = []

    for gval, g in sub.groupby(group_col):
        if len(g) < 5:
            continue
        cur_med = float(g["product_price"].median())
        cur_gap_pct = ((cur_med - overall_median) / overall_median) * 100.0 if overall_median > 0 else 0.0
        # Under a common reference price policy, comparable transactions align to reference_price
        sim_med = float(reference_price)
        sim_gap_pct = 0.0
        before_medians.append(cur_med)
        after_medians.append(sim_med)

        label = str(gval)
        if group_col == "advisor_id":
            label = f"{g['advisor_name'].iloc[0]} ({gval})"
        elif group_col == "store_id":
            label = f"{g['store_name'].iloc[0]} ({gval})"

        group_results.append(
            {
                "group_key": str(gval),
                "group_label": label,
                "sample_size": int(len(g)),
                "before_median_price": round(cur_med, 2),
                "before_gap_vs_median_pct": round(cur_gap_pct, 2),
                "after_simulated_price": round(sim_med, 2),
                "after_gap_vs_reference_pct": round(sim_gap_pct, 2),
            }
        )

    before_spread_pct = (
        round(((max(before_medians) - min(before_medians)) / overall_median) * 100.0, 2)
        if len(before_medians) >= 2 and overall_median > 0
        else 0.0
    )

    return {
        "is_hypothetical_simulation": True,
        "disclaimer": (
            "HYPOTHETICAL SIMULATION ONLY: Illustrates how standardizing pricing to a common reference price "
            "changes observed dispersion across historical comparable transactions. Does not predict actual "
            "customer acceptance or future dealership performance."
        ),
        "product_type": product_type,
        "reference_price": round(reference_price, 2),
        "comparable_count": int(len(sub)),
        "before_overall_median": round(overall_median, 2),
        "after_overall_median": round(reference_price, 2),
        "before_max_group_gap_pct": before_spread_pct,
        "after_max_group_gap_pct": 0.0,
        "groups": sorted(group_results, key=lambda x: x["before_median_price"], reverse=True),
    }
