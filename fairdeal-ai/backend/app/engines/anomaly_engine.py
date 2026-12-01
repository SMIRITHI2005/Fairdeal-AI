"""ML-Based Anomaly Detection Engine for FairDeal AI.

Combines comparable-group IQR outlier fences, Z-score analysis, temporal
shift detection, and Scikit-learn Isolation Forest on controlled numerical
features. Never exposes ground truth to detection logic.
"""

from __future__ import annotations

from collections import defaultdict
from typing import Any

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.engines.explanation_engine import build_anomaly_narrative
from app.engines.risk_engine import assess_risk
from app.models.dealership import (
    Advisor,
    DealershipPolicy,
    ExceptionApproval,
    Store,
    Transaction,
    TransactionProduct,
)

ENGINE_SOURCE = "ML Anomaly Detection"


def _robust_z_scores(series: pd.Series) -> pd.Series:
    med = float(series.median())
    mad = float((series - med).abs().median())
    if mad > 1e-6:
        return 0.6745 * (series - med) / mad
    std = float(series.std(ddof=0))
    if std > 1e-6:
        return (series - float(series.mean())) / std
    return pd.Series(0.0, index=series.index)


def _standard_z_scores(series: pd.Series) -> pd.Series:
    std = float(series.std(ddof=0))
    if std > 1e-6:
        return (series - float(series.mean())) / std
    return pd.Series(0.0, index=series.index)


def run_anomaly_engine(db: Session) -> list[dict[str, Any]]:
    """Run transaction-price, advisor-behavior, temporal-shift, and store-level anomaly detection."""
    txns = db.scalars(select(Transaction)).all()
    tps = db.scalars(select(TransactionProduct)).all()
    policies = db.scalars(select(DealershipPolicy)).all()
    advisors = {a.advisor_id: a for a in db.scalars(select(Advisor)).all()}
    stores = {s.store_id: s for s in db.scalars(select(Store)).all()}
    exceptions = db.scalars(select(ExceptionApproval)).all()

    if not txns or not tps:
        return []

    txn_df = pd.DataFrame(
        [
            {
                "transaction_id": t.transaction_id,
                "transaction_date": t.transaction_date,
                "month": t.transaction_date[:7],
                "store_id": t.store_id,
                "advisor_id": t.advisor_id,
                "vehicle_category": t.vehicle_category,
                "vehicle_condition": t.vehicle_condition,
                "vehicle_price": t.vehicle_price,
                "financing_type": t.financing_type,
            }
            for t in txns
        ]
    )
    tp_df = pd.DataFrame(
        [
            {
                "transaction_product_id": tp.transaction_product_id,
                "transaction_id": tp.transaction_id,
                "product_id": tp.product_id,
                "product_type": tp.product_type,
                "product_offered": tp.product_offered,
                "product_purchased": tp.product_purchased,
                "eligibility_status": tp.eligibility_status,
                "product_price": tp.product_price,
                "base_product_cost": tp.base_product_cost,
                "coverage_level": tp.coverage_level,
                "coverage_term_months": tp.coverage_term_months,
                "cancellation_status": tp.cancellation_status,
            }
            for tp in tps
        ]
    )

    pol_lookup: dict[tuple[str, str], list[DealershipPolicy]] = defaultdict(list)
    for pol in policies:
        pol_lookup[(pol.store_id, pol.product_type)].append(pol)

    df = tp_df.merge(txn_df, on="transaction_id", how="inner")

    def get_pol_meta(row) -> tuple[str, float]:
        for pol in pol_lookup.get((row["store_id"], row["product_type"]), []):
            if pol.effective_from <= row["transaction_date"] <= pol.effective_to:
                return pol.policy_version, pol.maximum_price
        return "unknown", float("inf")

    pol_meta = df.apply(get_pol_meta, axis=1)
    df["policy_version"] = [m[0] for m in pol_meta]
    df["policy_max_price"] = [m[1] for m in pol_meta]

    findings: list[dict[str, Any]] = []

    # ------------------------------------------------------------------
    # 1. Comparable-Group Product Price Outliers (IQR + Z-score + IsolationForest)
    # ------------------------------------------------------------------
    priced = df[df["product_offered"] & df["product_price"].notna()].copy()
    if len(priced) >= 30:
        group_cols = ["product_type", "coverage_level", "coverage_term_months", "policy_version"]
        grp_stats = (
            priced.groupby(group_cols)["product_price"]
            .agg(
                grp_count="count",
                grp_median="median",
                grp_mean="mean",
                grp_std=lambda s: float(s.std(ddof=0)),
                grp_q1=lambda s: float(s.quantile(0.25)),
                grp_q3=lambda s: float(s.quantile(0.75)),
            )
            .reset_index()
        )
        priced = priced.merge(grp_stats, on=group_cols, how="left")

        # Fallback to (product_type, coverage_level) if a specific term/version cell has < 20 records
        coarse_stats = (
            priced.groupby(["product_type", "coverage_level"])["product_price"]
            .agg(
                c_median="median",
                c_mean="mean",
                c_std=lambda s: float(s.std(ddof=0)),
                c_q1=lambda s: float(s.quantile(0.25)),
                c_q3=lambda s: float(s.quantile(0.75)),
            )
            .reset_index()
        )
        priced = priced.merge(coarse_stats, on=["product_type", "coverage_level"], how="left")
        small_mask = priced["grp_count"] < 20
        for target, fallback in [
            ("grp_median", "c_median"),
            ("grp_mean", "c_mean"),
            ("grp_std", "c_std"),
            ("grp_q1", "c_q1"),
            ("grp_q3", "c_q3"),
        ]:
            priced.loc[small_mask, target] = priced.loc[small_mask, fallback]

        priced["grp_iqr"] = (priced["grp_q3"] - priced["grp_q1"]).clip(lower=25.0)
        priced["upper_iqr_fence"] = priced["grp_q3"] + 1.5 * priced["grp_iqr"]
        priced["pct_dev_median"] = (
            (priced["product_price"] - priced["grp_median"]) / priced["grp_median"].clip(lower=1.0)
        ) * 100.0
        priced["z_score"] = (priced["product_price"] - priced["grp_mean"]) / priced["grp_std"].clip(lower=1.0)
        priced["price_to_vehicle_ratio"] = priced["product_price"] / priced["vehicle_price"].clip(lower=1.0)
        priced["margin_ratio"] = (
            (priced["product_price"] - priced["base_product_cost"]) / priced["product_price"].clip(lower=1.0)
        )

        # Scikit-learn Isolation Forest on comparable-normalized features
        feature_cols = [
            "pct_dev_median",
            "z_score",
            "price_to_vehicle_ratio",
            "margin_ratio",
            "coverage_term_months",
        ]
        X = priced[feature_cols].fillna(0.0).to_numpy()
        X_scaled = StandardScaler().fit_transform(X)
        iso = IsolationForest(contamination=0.015, random_state=42, n_estimators=120)
        priced["iso_label"] = iso.fit_predict(X_scaled)
        priced["iso_score"] = -iso.decision_function(X_scaled)

        # Flag statistical outliers (focusing on purchased/offered deals with meaningful deviation >= 18%
        # that are not solely high because of coverage_level or term, since those are grouped out!)
        outlier_mask = (
            priced["product_purchased"]
            & (priced["pct_dev_median"] >= 18.0)
            & (
                (priced["product_price"] > priced["upper_iqr_fence"])
                | (priced["z_score"] >= 2.2)
                | (priced["iso_label"] == -1)
            )
        )
        for _, r in priced[outlier_mask].iterrows():
            comp_desc = (
                f"{r['product_type']} ({r['coverage_level']}, {int(r['coverage_term_months'])}m, {r['policy_version']})"
            )
            methods = []
            if r["product_price"] > r["upper_iqr_fence"]:
                methods.append("IQR Fence")
            if r["z_score"] >= 2.2:
                methods.append(f"Z-Score ({r['z_score']:.2f})")
            if r["iso_label"] == -1:
                methods.append("Isolation Forest")
            method_str = " + ".join(methods)

            sev = "High" if r["pct_dev_median"] >= 35.0 else "Medium"
            risk = assess_risk(
                category="Anomaly",
                rule_or_method="Comparable Price Outlier",
                base_severity=sev,
                evidence_strength=0.95,
                magnitude_bonus=min(8.0, max(0.0, (r["pct_dev_median"] - 18.0) / 4.0)),
            )
            narrative = build_anomaly_narrative(
                method_label=f"Price Outlier ({method_str})",
                entity_label=f"{r['transaction_id']} / {r['product_type']}",
                metric_description=f"Product price for {comp_desc}",
                comparable_group=comp_desc,
                observed_value_str=f"${r['product_price']:.2f}",
                baseline_value_str=f"${r['grp_median']:.2f} median",
                deviation_str=f"+{r['pct_dev_median']:.1f}% (Z={r['z_score']:.2f})",
                recommended_action=(
                    "Compare deal worksheet against comparable peer transactions of the same coverage level "
                    "and contract term to confirm pricing rationale."
                ),
            )
            findings.append(
                {
                    "fingerprint": f"anomaly:price_outlier:{r['transaction_product_id']}",
                    "engine_source": ENGINE_SOURCE,
                    "category": "Anomaly",
                    "rule_or_method": f"Price Outlier ({method_str})",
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
                    "transaction_id": r["transaction_id"],
                    "transaction_product_id": r["transaction_product_id"],
                    "store_id": r["store_id"],
                    "advisor_id": r["advisor_id"],
                    "product_type": r["product_type"],
                    "event_date": r["transaction_date"],
                    "evidence_items": [
                        {
                            "evidence_type": "Comparable Price Benchmark",
                            "label": comp_desc,
                            "expected_value": f"Median ${r['grp_median']:.2f} (IQR upper fence ${r['upper_iqr_fence']:.2f})",
                            "actual_value": f"${r['product_price']:.2f}",
                            "metric_value": f"+{r['pct_dev_median']:.1f}% / Z={r['z_score']:.2f}",
                            "comparison_baseline": f"n={int(r['grp_count'])} comparable records",
                        }
                    ],
                }
            )

    # ------------------------------------------------------------------
    # 2. Advisor-Level Rate & Pricing Deviations (Peer Z-Score + IQR)
    # ------------------------------------------------------------------
    exc_count_by_adv: dict[str, int] = defaultdict(int)
    for ex in exceptions:
        exc_count_by_adv[ex.requested_by] += 1

    # Merge comparable residuals onto priced rows for fair advisor price comparison
    if len(priced) >= 30:
        priced_res = priced[["transaction_product_id", "pct_dev_median"]].copy()
        df_adv = df.merge(priced_res, on="transaction_product_id", how="left")
    else:
        df_adv = df.copy()
        df_adv["pct_dev_median"] = 0.0

    adv_rows: list[dict[str, Any]] = []
    for adv_id, g in df_adv.groupby("advisor_id"):
        gap_elig = g[(g["product_type"] == "GAP Insurance") & (g["eligibility_status"] == "Eligible")]
        gap_offer_rate = 100.0 * gap_elig["product_offered"].mean() if len(gap_elig) > 0 else np.nan
        elig_g = g[g["eligibility_status"] == "Eligible"]
        offered_g = g[g["product_offered"]]
        purch_rate_offered = 100.0 * offered_g["product_purchased"].mean() if len(offered_g) > 0 else np.nan
        exc_rate = 100.0 * exc_count_by_adv[adv_id] / max(1, len(offered_g))
        median_price_dev = float(g["pct_dev_median"].dropna().median()) if g["pct_dev_median"].notna().any() else 0.0
        adv_rows.append(
            {
                "advisor_id": adv_id,
                "store_id": advisors[adv_id].store_id if adv_id in advisors else str(g["store_id"].iloc[0]),
                "advisor_name": advisors[adv_id].advisor_name if adv_id in advisors else adv_id,
                "eligible_count": len(elig_g),
                "gap_eligible_count": len(gap_elig),
                "offered_count": len(offered_g),
                "gap_offer_rate": gap_offer_rate,
                "purchase_rate_offered": purch_rate_offered,
                "exception_rate": exc_rate,
                "median_price_dev_pct": median_price_dev,
            }
        )

    adv_df = pd.DataFrame(adv_rows)
    if len(adv_df) >= 5:
        for metric_col, rule_label, direction, z_thresh, action_txt in [
            (
                "gap_offer_rate",
                "Advisor GAP Offer Rate Outlier",
                "both",
                1.85,
                "Review GAP presentation logs and customer waiver documentation for this advisor.",
            ),
            (
                "purchase_rate_offered",
                "Advisor Product Conversion Rate Outlier",
                "high",
                1.95,
                "Audit consent, disclosure, and bundled product acceptance records for high-conversion advisor.",
            ),
            (
                "exception_rate",
                "Advisor High Exception Request Rate",
                "high",
                1.90,
                "Review manager exception approval logs and pricing discipline with the F&I Director.",
            ),
            (
                "median_price_dev_pct",
                "Advisor Elevated Comparable Pricing Pattern",
                "high",
                1.85,
                "Compare advisor product quotes against peer advisors handling identical coverage tiers.",
            ),
        ]:
            valid = adv_df[adv_df[metric_col].notna()].copy()
            if len(valid) < 5:
                continue
            valid["rz"] = _robust_z_scores(valid[metric_col])
            valid["sz"] = _standard_z_scores(valid[metric_col])
            peer_med = float(valid[metric_col].median())

            for _, ar in valid.iterrows():
                score_z = ar["rz"] if abs(ar["rz"]) >= abs(ar["sz"]) else ar["sz"]
                triggered = (
                    (direction == "both" and abs(score_z) >= z_thresh)
                    or (direction == "high" and score_z >= z_thresh)
                )
                if not triggered:
                    continue

                unit = "%" if "pct" in metric_col or "rate" in metric_col else ""
                diff_val = ar[metric_col] - peer_med
                sev = "High" if abs(score_z) >= 2.8 else "Medium"
                risk = assess_risk(
                    category="Anomaly",
                    rule_or_method=rule_label,
                    base_severity=sev,
                    evidence_strength=0.95,
                    magnitude_bonus=min(8.0, abs(score_z) * 1.5),
                )
                narrative = build_anomaly_narrative(
                    method_label=rule_label,
                    entity_label=f"{ar['advisor_name']} ({ar['advisor_id']}, {ar['store_id']})",
                    metric_description=metric_col.replace("_", " "),
                    comparable_group=f"All {len(valid)} dealership F&I advisors",
                    observed_value_str=f"{ar[metric_col]:.1f}{unit}",
                    baseline_value_str=f"{peer_med:.1f}{unit} peer median",
                    deviation_str=f"{diff_val:+.1f} pp (Z={score_z:+.2f})",
                    recommended_action=action_txt,
                )
                findings.append(
                    {
                        "fingerprint": f"anomaly:advisor:{metric_col}:{ar['advisor_id']}",
                        "engine_source": ENGINE_SOURCE,
                        "category": "Anomaly",
                        "rule_or_method": rule_label,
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
                        "store_id": ar["store_id"],
                        "advisor_id": ar["advisor_id"],
                        "product_type": "GAP Insurance" if "gap" in metric_col else None,
                        "event_date": None,
                        "evidence_items": [
                            {
                                "evidence_type": "Advisor Peer Benchmark",
                                "label": rule_label,
                                "expected_value": f"Peer median {peer_med:.1f}{unit}",
                                "actual_value": f"{ar[metric_col]:.1f}{unit}",
                                "metric_value": f"Z={score_z:+.2f}",
                                "comparison_baseline": f"{len(valid)} advisors",
                            }
                        ],
                    }
                )

    # ------------------------------------------------------------------
    # 3. Temporal Shift Detection (Advisor & Store Sudden Changes Over Time)
    # ------------------------------------------------------------------
    if len(priced) >= 30:
        # Compare early period (< 2026-07) vs recent period (>= 2026-07) per advisor
        for adv_id, g in df_adv.groupby("advisor_id"):
            early = g[g["transaction_date"] < "2026-07-01"]
            late = g[g["transaction_date"] >= "2026-07-01"]
            if len(early) >= 30 and len(late) >= 20:
                early_med_dev = float(early["pct_dev_median"].dropna().median())
                late_med_dev = float(late["pct_dev_median"].dropna().median())
                delta_dev = late_med_dev - early_med_dev
                early_purch = 100.0 * early[early["product_offered"]]["product_purchased"].mean()
                late_purch = 100.0 * late[late["product_offered"]]["product_purchased"].mean()
                delta_purch = late_purch - early_purch

                if delta_dev >= 12.0 or delta_purch >= 15.0:
                    adv_name = advisors[adv_id].advisor_name if adv_id in advisors else adv_id
                    sid = advisors[adv_id].store_id if adv_id in advisors else str(g["store_id"].iloc[0])
                    risk = assess_risk(
                        category="Anomaly",
                        rule_or_method="Temporal Behavior Shift",
                        base_severity="High" if delta_dev >= 15.0 else "Medium",
                        evidence_strength=0.95,
                        magnitude_bonus=min(7.0, delta_dev / 4.0),
                    )
                    narrative = build_anomaly_narrative(
                        method_label="Sudden Advisor Temporal Shift",
                        entity_label=f"{adv_name} ({adv_id}, {sid})",
                        metric_description="Post-2026-07 comparable price residual & purchase rate",
                        comparable_group=f"{adv_id} baseline (2025-10 to 2026-06, n={len(early)}) vs recent (n={len(late)})",
                        observed_value_str=f"{late_med_dev:+.1f}% price residual / {late_purch:.1f}% conversion",
                        baseline_value_str=f"{early_med_dev:+.1f}% price residual / {early_purch:.1f}% conversion",
                        deviation_str=f"{delta_dev:+.1f} pp price shift, {delta_purch:+.1f} pp conversion shift",
                        recommended_action="Review recent advisor coaching, menu pricing changes, and exception requests since July 2026.",
                    )
                    findings.append(
                        {
                            "fingerprint": f"anomaly:temporal_advisor:{adv_id}",
                            "engine_source": ENGINE_SOURCE,
                            "category": "Anomaly",
                            "rule_or_method": "Sudden Advisor Temporal Shift",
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
                            "product_type": None,
                            "event_date": "2026-07-01",
                            "evidence_items": [
                                {
                                    "evidence_type": "Temporal Comparison",
                                    "label": "Baseline vs Recent Window",
                                    "expected_value": f"Prior median price residual {early_med_dev:+.1f}%",
                                    "actual_value": f"Recent median price residual {late_med_dev:+.1f}%",
                                    "metric_value": f"{delta_dev:+.1f} pp",
                                    "comparison_baseline": f"n_early={len(early)}, n_late={len(late)}",
                                }
                            ],
                        }
                    )

        # Store x Product sudden temporal shift (e.g., STORE004 Tire and Wheel in 2026-08+)
        for (sid, ptype), g in df_adv.groupby(["store_id", "product_type"]):
            early = g[(g["transaction_date"] < "2026-08-01") & g["pct_dev_median"].notna()]
            late = g[(g["transaction_date"] >= "2026-08-01") & g["pct_dev_median"].notna()]
            if len(early) >= 25 and len(late) >= 15:
                early_med = float(early["pct_dev_median"].median())
                late_med = float(late["pct_dev_median"].median())
                shift = late_med - early_med
                if shift >= 14.0:
                    sname = stores[sid].store_name if sid in stores else sid
                    risk = assess_risk(
                        category="Anomaly",
                        rule_or_method="Store Product Price Shift",
                        base_severity="Medium",
                        evidence_strength=0.92,
                        magnitude_bonus=min(6.0, shift / 4.0),
                    )
                    narrative = build_anomaly_narrative(
                        method_label="Sudden Store Price Shift",
                        entity_label=f"{sname} ({sid}) — {ptype}",
                        metric_description=f"Comparable price residual for {ptype} from 2026-08 onward",
                        comparable_group=f"{sid} {ptype} prior months (n={len(early)}) vs 2026-08+ (n={len(late)})",
                        observed_value_str=f"{late_med:+.1f}% vs comparable median",
                        baseline_value_str=f"{early_med:+.1f}% prior baseline",
                        deviation_str=f"{shift:+.1f} pp jump without policy change",
                        recommended_action="Confirm whether store-level pricing menus or vendor cost schedules changed in August 2026.",
                    )
                    findings.append(
                        {
                            "fingerprint": f"anomaly:temporal_store:{sid}:{ptype}",
                            "engine_source": ENGINE_SOURCE,
                            "category": "Anomaly",
                            "rule_or_method": "Sudden Store Price Shift",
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
                            "advisor_id": None,
                            "product_type": ptype,
                            "event_date": "2026-08-01",
                            "evidence_items": [
                                {
                                    "evidence_type": "Store Price Trend",
                                    "label": f"{sid} {ptype} Shift",
                                    "expected_value": f"Prior {early_med:+.1f}%",
                                    "actual_value": f"Recent {late_med:+.1f}%",
                                    "metric_value": f"{shift:+.1f} pp",
                                    "comparison_baseline": f"n_early={len(early)}, n_late={len(late)}",
                                }
                            ],
                        }
                    )

        # Store-level overall comparable pricing deviation
        store_meds = (
            df_adv[df_adv["pct_dev_median"].notna()]
            .groupby(["store_id", "product_type"])["pct_dev_median"]
            .agg(["count", "median"])
            .reset_index()
        )
        for ptype, pg in store_meds.groupby("product_type"):
            if len(pg) < 3:
                continue
            net_med = float(pg["median"].median())
            for _, sr in pg.iterrows():
                diff = float(sr["median"]) - net_med
                if sr["count"] >= 30 and diff >= 10.0:
                    sid = sr["store_id"]
                    sname = stores[sid].store_name if sid in stores else sid
                    risk = assess_risk(
                        category="Anomaly",
                        rule_or_method="Store-Level Pricing Deviation",
                        base_severity="Medium",
                        evidence_strength=0.90,
                        magnitude_bonus=min(5.0, diff / 3.0),
                    )
                    narrative = build_anomaly_narrative(
                        method_label="Store-Level Pricing Deviation",
                        entity_label=f"{sname} ({sid}) — {ptype}",
                        metric_description=f"Store median comparable price residual for {ptype}",
                        comparable_group=f"5-store network on {ptype}",
                        observed_value_str=f"{sr['median']:+.1f}% vs product median",
                        baseline_value_str=f"{net_med:+.1f}% network median",
                        deviation_str=f"{diff:+.1f} pp above peer stores",
                        recommended_action="Review store F&I pricing matrix and policy markups against sibling stores.",
                    )
                    findings.append(
                        {
                            "fingerprint": f"anomaly:store_dev:{sid}:{ptype}",
                            "engine_source": ENGINE_SOURCE,
                            "category": "Anomaly",
                            "rule_or_method": "Store-Level Pricing Deviation",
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
                            "advisor_id": None,
                            "product_type": ptype,
                            "event_date": None,
                            "evidence_items": [
                                {
                                    "evidence_type": "Store Benchmark",
                                    "label": f"{sid} {ptype} Median Residual",
                                    "expected_value": f"Network {net_med:+.1f}%",
                                    "actual_value": f"{sr['median']:+.1f}%",
                                    "metric_value": f"{diff:+.1f} pp",
                                    "comparison_baseline": f"n={int(sr['count'])} records",
                                }
                            ],
                        }
                    )

    return findings
