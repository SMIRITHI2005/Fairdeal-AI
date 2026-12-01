"""Compliance, Anomaly, Fairness Lab, Pricing, Simulator, and Evaluation endpoints."""

from __future__ import annotations

from collections import defaultdict
from typing import Annotated

import pandas as pd
from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_manager
from app.engines.fairness_engine import (
    get_fairness_lab_analysis,
    simulate_fairness_reference_price,
)
from app.models.audit import Finding, ManagerUser
from app.models.dealership import Advisor, Store, Transaction, TransactionProduct
from app.schemas import FairnessSimulationRequest
from app.services.analysis_service import run_all_engines_and_persist
from app.services.evaluation_service import evaluate_engines_against_ground_truth

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/filters")
def get_analytics_filters(db: Session = Depends(get_db)):
    """Return available stores, advisors, product types, and categories for UI selectors."""
    stores = [
        {"store_id": s.store_id, "store_name": s.store_name, "region": s.region, "state": s.state}
        for s in db.scalars(select(Store).order_by(Store.store_id)).all()
    ]
    advisors = [
        {
            "advisor_id": a.advisor_id,
            "advisor_name": a.advisor_name,
            "store_id": a.store_id,
            "advisor_role": a.advisor_role,
        }
        for a in db.scalars(select(Advisor).order_by(Advisor.advisor_id)).all()
    ]
    product_types = list(
        db.scalars(select(TransactionProduct.product_type).distinct().order_by(TransactionProduct.product_type)).all()
    )
    vehicle_categories = list(
        db.scalars(select(Transaction.vehicle_category).distinct().order_by(Transaction.vehicle_category)).all()
    )
    financing_types = list(
        db.scalars(select(Transaction.financing_type).distinct().order_by(Transaction.financing_type)).all()
    )
    return {
        "stores": stores,
        "advisors": advisors,
        "product_types": product_types,
        "vehicle_categories": vehicle_categories,
        "financing_types": financing_types,
    }


@router.get("/compliance")
def get_compliance_analytics(db: Session = Depends(get_db)):
    """Aggregate compliance findings by rule, severity, store, and product."""
    rows = list(
        db.scalars(select(Finding).where(Finding.category == "Compliance")).all()
    )
    by_rule: dict[str, int] = defaultdict(int)
    by_severity: dict[str, int] = defaultdict(int)
    by_store: dict[str, int] = defaultdict(int)
    by_product: dict[str, int] = defaultdict(int)

    for f in rows:
        by_rule[f.rule_or_method] += 1
        by_severity[f.severity] += 1
        if f.store_id:
            by_store[f.store_id] += 1
        if f.product_type:
            by_product[f.product_type] += 1

    return {
        "total_compliance_findings": len(rows),
        "by_rule": [{"rule": k, "count": v} for k, v in sorted(by_rule.items(), key=lambda x: -x[1])],
        "by_severity": by_severity,
        "by_store": [{"store_id": k, "count": v} for k, v in sorted(by_store.items())],
        "by_product": [{"product_type": k, "count": v} for k, v in sorted(by_product.items(), key=lambda x: -x[1])],
    }


@router.get("/anomalies")
def get_anomaly_analytics(db: Session = Depends(get_db)):
    """Aggregate ML anomaly detection outputs by method, store, and advisor."""
    rows = list(
        db.scalars(select(Finding).where(Finding.category == "Anomaly")).all()
    )
    by_method: dict[str, int] = defaultdict(int)
    by_store: dict[str, int] = defaultdict(int)
    by_advisor: dict[str, int] = defaultdict(int)

    for f in rows:
        by_method[f.rule_or_method] += 1
        if f.store_id:
            by_store[f.store_id] += 1
        if f.advisor_id:
            by_advisor[f.advisor_id] += 1

    return {
        "total_anomaly_findings": len(rows),
        "by_method": [{"method": k, "count": v} for k, v in sorted(by_method.items(), key=lambda x: -x[1])],
        "by_store": [{"store_id": k, "count": v} for k, v in sorted(by_store.items())],
        "top_advisors": [{"advisor_id": k, "count": v} for k, v in sorted(by_advisor.items(), key=lambda x: -x[1])[:10]],
    }


@router.get("/fairness")
def get_fairness_analytics(
    product_type: Annotated[str, Query()] = "Extended Warranty",
    store_id: Annotated[str | None, Query()] = None,
    advisor_id: Annotated[str | None, Query()] = None,
    metric: Annotated[str, Query(pattern="^(offer_rate|purchase_rate|pricing)$")] = "offer_rate",
    db: Session = Depends(get_db),
):
    """Interactive Fairness Lab analysis endpoint."""
    return get_fairness_lab_analysis(
        db,
        product_type=product_type,
        store_id=store_id,
        advisor_id=advisor_id,
        metric=metric,
    )


@router.get("/pricing")
def get_pricing_analytics(
    product_type: str | None = None,
    db: Session = Depends(get_db),
):
    """Return comparable median pricing summary grouped by product, coverage level, and term."""
    stmt = select(
        TransactionProduct.product_type,
        TransactionProduct.coverage_level,
        TransactionProduct.coverage_term_months,
        TransactionProduct.product_price,
    ).where(
        TransactionProduct.product_offered.is_(True),
        TransactionProduct.product_price.is_not(None),
    )
    if product_type:
        stmt = stmt.where(TransactionProduct.product_type == product_type)

    rows = db.execute(stmt).all()
    if not rows:
        return {"groups": []}

    df = pd.DataFrame(
        rows,
        columns=["product_type", "coverage_level", "coverage_term_months", "product_price"],
    )
    grouped = (
        df.groupby(["product_type", "coverage_level", "coverage_term_months"])["product_price"]
        .agg(
            count="count",
            median_price="median",
            q1=lambda s: float(s.quantile(0.25)),
            q3=lambda s: float(s.quantile(0.75)),
            min_price="min",
            max_price="max",
        )
        .reset_index()
        .sort_values(["product_type", "coverage_level", "coverage_term_months"])
    )
    return {
        "groups": [
            {
                "product_type": r["product_type"],
                "coverage_level": r["coverage_level"],
                "coverage_term_months": int(r["coverage_term_months"]),
                "count": int(r["count"]),
                "median_price": round(float(r["median_price"]), 2),
                "q1": round(float(r["q1"]), 2),
                "q3": round(float(r["q3"]), 2),
                "min_price": round(float(r["min_price"]), 2),
                "max_price": round(float(r["max_price"]), 2),
            }
            for _, r in grouped.iterrows()
        ]
    }


@router.post("/fairness/simulate")
def simulate_fairness(
    payload: FairnessSimulationRequest,
    db: Session = Depends(get_db),
):
    """Run hypothetical What-If reference price simulation across comparable groups."""
    return simulate_fairness_reference_price(
        db,
        product_type=payload.product_type,
        reference_price=payload.reference_price,
        store_id=payload.store_id,
        coverage_level=payload.coverage_level,
        coverage_term_months=payload.coverage_term_months,
        vehicle_category=payload.vehicle_category,
        financing_type=payload.financing_type,
        group_by=payload.group_by,
    )


@router.post("/run")
def trigger_engine_rerun(
    db: Session = Depends(get_db),
    current_user: ManagerUser = Depends(get_current_manager),
):
    """Rerun Compliance, Anomaly, and Fairness engines idempotently (Manager auth required)."""
    run_rec = run_all_engines_and_persist(db, triggered_by=current_user.username)
    return {
        "run_id": run_rec.run_id,
        "engine_version": run_rec.engine_version,
        "triggered_by": run_rec.triggered_by,
        "total_transactions_scanned": run_rec.total_transactions_scanned,
        "compliance_findings_count": run_rec.compliance_findings_count,
        "anomaly_findings_count": run_rec.anomaly_findings_count,
        "fairness_findings_count": run_rec.fairness_findings_count,
        "completed_at": run_rec.completed_at,
    }


@router.get("/evaluation")
def get_ground_truth_evaluation(
    db: Session = Depends(get_db),
    _current_user: ManagerUser = Depends(get_current_manager),
):
    """Post-hoc benchmark against test_ground_truth.csv (Manager auth required)."""
    return evaluate_engines_against_ground_truth(db)
