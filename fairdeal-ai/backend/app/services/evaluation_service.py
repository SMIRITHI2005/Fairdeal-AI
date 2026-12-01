"""Evaluation service comparing engine detections against test_ground_truth.csv.

IMPORTANT: test_ground_truth.csv is NEVER used as input to any analytical engine.
It is loaded strictly for post-hoc precision/recall/F1 benchmarking.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.audit import Finding
from app.models.dealership import Transaction


def evaluate_engines_against_ground_truth(
    db: Session,
    ground_truth_path: Path | None = None,
) -> dict[str, Any]:
    """Evaluate Compliance, ML Anomaly, and Fairness engines against test_ground_truth.csv."""
    settings = get_settings()
    gt_path = ground_truth_path or (settings.dataset_dir / "test_ground_truth.csv")
    if not gt_path.exists():
        return {
            "available": False,
            "message": f"Ground truth file not found at {gt_path.name}",
            "engines": [],
        }

    gt_df = pd.read_csv(gt_path, dtype=str, keep_default_na=False)
    gt_df["expected_detection_bool"] = gt_df["expected_detection"].str.lower() == "true"

    findings = list(db.scalars(select(Finding)).all())
    txns_map = {
        t.transaction_id: (t.store_id, t.advisor_id)
        for t in db.scalars(select(Transaction)).all()
    }

    # Index detected findings per engine for fast matching
    txp_detected_by_engine: dict[str, set[str]] = {}
    txn_detected_by_engine: dict[str, set[str]] = {}
    adv_detected_by_engine: dict[str, set[str]] = {}
    store_detected_by_engine: dict[str, set[str]] = {}

    for f in findings:
        eng = f.engine_source
        if f.transaction_product_id:
            txp_detected_by_engine.setdefault(eng, set()).add(f.transaction_product_id)
        if f.transaction_id:
            txn_detected_by_engine.setdefault(eng, set()).add(f.transaction_id)
        if f.advisor_id:
            adv_detected_by_engine.setdefault(eng, set()).add(f.advisor_id)
        if f.store_id:
            store_detected_by_engine.setdefault(eng, set()).add(f.store_id)

    engine_results: list[dict[str, Any]] = []
    overall_tp = overall_fp = overall_fn = overall_tn = 0

    for engine_name, grp in gt_df.groupby("expected_engine"):
        tp_cnt = fp_cnt = fn_cnt = tn_cnt = 0
        missed_cases: list[dict[str, str]] = []
        false_positives: list[dict[str, str]] = []

        txp_set = txp_detected_by_engine.get(engine_name, set())
        txn_set = txn_detected_by_engine.get(engine_name, set())
        adv_set = adv_detected_by_engine.get(engine_name, set())
        store_set = store_detected_by_engine.get(engine_name, set())

        for _, row in grp.iterrows():
            expected = bool(row["expected_detection_bool"])
            tid = row["transaction_id"]
            txp_id = row["transaction_product_id"]
            cond = row["injected_condition"]
            store_id, adv_id = txns_map.get(tid, (None, None))

            # Match exact transaction_product_id for product-level cases;
            # match entity-level for aggregate advisor/store/fairness tests.
            is_aggregate_case = row["scenario_type"] in (
                "Advisor/Store Anomaly",
                "Fairness Disparity",
            )
            detected = txp_id in txp_set
            if not detected and is_aggregate_case:
                if tid in txn_set:
                    detected = True
                elif "store" in cond and store_id in store_set:
                    detected = True
                elif adv_id in adv_set:
                    detected = True

            # For small_sample_group_withhold, verify no Fairness finding falsely targeted STORE005 + EV/Hybrid + Lease
            if cond == "small_sample_group_withhold":
                detected = any(
                    f.engine_source == "Fairness Analytics"
                    and f.store_id == "STORE005"
                    and "EV/Hybrid" in (f.comparable_group or "")
                    for f in findings
                )

            if expected and detected:
                tp_cnt += 1
            elif expected and not detected:
                fn_cnt += 1
                missed_cases.append(
                    {
                        "test_case_id": row["test_case_id"],
                        "transaction_id": tid,
                        "transaction_product_id": txp_id,
                        "injected_condition": cond,
                    }
                )
            elif not expected and detected:
                fp_cnt += 1
                false_positives.append(
                    {
                        "test_case_id": row["test_case_id"],
                        "transaction_id": tid,
                        "transaction_product_id": txp_id,
                        "injected_condition": cond,
                    }
                )
            else:
                tn_cnt += 1

        precision = round(tp_cnt / (tp_cnt + fp_cnt), 4) if (tp_cnt + fp_cnt) > 0 else 1.0
        recall = round(tp_cnt / (tp_cnt + fn_cnt), 4) if (tp_cnt + fn_cnt) > 0 else 1.0
        f1 = (
            round(2 * precision * recall / (precision + recall), 4)
            if (precision + recall) > 0
            else 0.0
        )

        overall_tp += tp_cnt
        overall_fp += fp_cnt
        overall_fn += fn_cnt
        overall_tn += tn_cnt

        engine_results.append(
            {
                "engine_name": engine_name,
                "total_test_cases": int(len(grp)),
                "true_positives": tp_cnt,
                "false_positives": fp_cnt,
                "false_negatives": fn_cnt,
                "true_negatives": tn_cnt,
                "detection_count": tp_cnt + fp_cnt,
                "precision": precision,
                "recall": recall,
                "f1_score": f1,
                "missed_sample": missed_cases[:10],
                "false_positive_sample": false_positives[:10],
            }
        )

    ov_prec = round(overall_tp / (overall_tp + overall_fp), 4) if (overall_tp + overall_fp) > 0 else 1.0
    ov_rec = round(overall_tp / (overall_tp + overall_fn), 4) if (overall_tp + overall_fn) > 0 else 1.0
    ov_f1 = round(2 * ov_prec * ov_rec / (ov_prec + ov_rec), 4) if (ov_prec + ov_rec) > 0 else 0.0

    return {
        "available": True,
        "total_test_cases": int(len(gt_df)),
        "overall": {
            "true_positives": overall_tp,
            "false_positives": overall_fp,
            "false_negatives": overall_fn,
            "true_negatives": overall_tn,
            "precision": ov_prec,
            "recall": ov_rec,
            "f1_score": ov_f1,
        },
        "engines": engine_results,
    }
