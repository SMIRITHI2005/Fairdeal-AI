"""Overview Command Center summary & trend aggregation service."""

from __future__ import annotations

from collections import defaultdict
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.audit import AnalysisRun, Finding, InvestigationHistory
from app.models.dealership import Advisor, Store, Transaction, TransactionProduct


def get_dashboard_summary(db: Session) -> dict[str, Any]:
    """Return focused high-signal metrics and Priority Investigations for the Overview page."""
    total_txns = int(db.scalar(select(func.count()).select_from(Transaction)) or 0)
    total_tp = int(db.scalar(select(func.count()).select_from(TransactionProduct)) or 0)

    attention_statuses = ("Open", "Under Review")
    findings_requiring_attention = int(
        db.scalar(
            select(func.count())
            .select_from(Finding)
            .where(Finding.status.in_(attention_statuses))
        )
        or 0
    )

    # Compliance risk distribution by severity
    comp_sev_rows = db.execute(
        select(Finding.severity, func.count())
        .where(Finding.category == "Compliance")
        .group_by(Finding.severity)
    ).all()
    compliance_risk_distribution = {sev: int(cnt) for sev, cnt in comp_sev_rows}

    category_rows = db.execute(
        select(Finding.category, func.count()).group_by(Finding.category)
    ).all()
    findings_by_category = {cat: int(cnt) for cat, cnt in category_rows}

    fairness_signals = int(
        db.scalar(
            select(func.count())
            .select_from(Finding)
            .where(Finding.category == "Fairness", Finding.status.in_(attention_statuses))
        )
        or 0
    )

    advisors_map = {a.advisor_id: a.advisor_name for a in db.scalars(select(Advisor)).all()}
    stores_map = {s.store_id: s.store_name for s in db.scalars(select(Store)).all()}

    # Priority Investigations: top 6 highest-risk Open/Under Review items balanced across engines
    priority_rows: list[Finding] = []
    for cat in ("Compliance", "Fairness", "Anomaly"):
        top_cat = list(
            db.scalars(
                select(Finding)
                .where(Finding.category == cat, Finding.status.in_(attention_statuses))
                .order_by(Finding.risk_score.desc(), Finding.finding_id.asc())
                .limit(2)
            ).all()
        )
        priority_rows.extend(top_cat)
    priority_rows.sort(key=lambda f: f.risk_score, reverse=True)

    priority_investigations = [
        {
            "finding_id": f.finding_id,
            "title": f.title,
            "category": f.category,
            "severity": f.severity,
            "risk_score": f.risk_score,
            "status": f.status,
            "advisor_id": f.advisor_id,
            "advisor_name": advisors_map.get(f.advisor_id) if f.advisor_id else None,
            "store_id": f.store_id,
            "store_name": stores_map.get(f.store_id) if f.store_id else None,
            "short_explanation": f.summary,
            "date": f.event_date or f.detected_at[:10],
        }
        for f in priority_rows[:6]
    ]

    recent_history = list(
        db.scalars(
            select(InvestigationHistory)
            .order_by(InvestigationHistory.changed_at.desc(), InvestigationHistory.id.desc())
            .limit(8)
        ).all()
    )
    recent_activity = [
        {
            "finding_id": h.finding_id,
            "previous_status": h.previous_status,
            "new_status": h.new_status,
            "changed_by": h.changed_by,
            "comment": h.comment,
            "changed_at": h.changed_at,
        }
        for h in recent_history
    ]

    latest_run = db.scalar(
        select(AnalysisRun).order_by(AnalysisRun.completed_at.desc()).limit(1)
    )

    return {
        "total_transactions_analysed": total_txns,
        "total_product_records": total_tp,
        "findings_requiring_attention": findings_requiring_attention,
        "fairness_signals_requiring_review": fairness_signals,
        "compliance_risk_distribution": compliance_risk_distribution,
        "findings_by_category": findings_by_category,
        "priority_investigations": priority_investigations,
        "recent_investigation_activity": recent_activity,
        "last_analysis_run": (
            {
                "run_id": latest_run.run_id,
                "completed_at": latest_run.completed_at,
                "compliance_findings_count": latest_run.compliance_findings_count,
                "anomaly_findings_count": latest_run.anomaly_findings_count,
                "fairness_findings_count": latest_run.fairness_findings_count,
            }
            if latest_run
            else None
        ),
    }


def get_dashboard_trends(db: Session) -> list[dict[str, Any]]:
    """Return monthly trend series of transaction volume and detected risk signals."""
    txns = db.execute(select(Transaction.transaction_date)).all()
    monthly_txns: dict[str, int] = defaultdict(int)
    for (tdate,) in txns:
        if tdate:
            monthly_txns[tdate[:7]] += 1

    findings = db.execute(
        select(Finding.event_date, Finding.category)
        .where(Finding.event_date.is_not(None))
    ).all()
    monthly_comp: dict[str, int] = defaultdict(int)
    monthly_anom: dict[str, int] = defaultdict(int)
    for edate, cat in findings:
        m = edate[:7]
        if cat == "Compliance":
            monthly_comp[m] += 1
        elif cat == "Anomaly":
            monthly_anom[m] += 1

    months = sorted(monthly_txns.keys())
    return [
        {
            "month": m,
            "transactions": monthly_txns[m],
            "compliance_findings": monthly_comp[m],
            "anomaly_findings": monthly_anom[m],
        }
        for m in months
    ]
