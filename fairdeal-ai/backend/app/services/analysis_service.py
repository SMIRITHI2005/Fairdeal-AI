"""Orchestrates all three analytical engines and persists findings idempotently."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.engines.anomaly_engine import run_anomaly_engine
from app.engines.compliance_engine import run_compliance_engine
from app.engines.fairness_engine import run_fairness_engine
from app.models.audit import AnalysisRun, Finding, FindingEvidence, InvestigationHistory

ENGINE_VERSION = "1.0.0"


def run_all_engines_and_persist(
    db: Session, triggered_by: str = "system"
) -> AnalysisRun:
    """
    Execute Compliance, Anomaly, and Fairness engines and upsert findings
    without duplicating records or overwriting manager investigation state.
    """
    started_at = datetime.now(timezone.utc).isoformat()
    run_id = f"RUN-{uuid.uuid4().hex[:10].upper()}"

    compliance_findings = run_compliance_engine(db)
    anomaly_findings = run_anomaly_engine(db)
    fairness_findings = run_fairness_engine(db)

    all_generated = compliance_findings + anomaly_findings + fairness_findings

    existing_by_fp: dict[str, Finding] = {
        f.fingerprint: f for f in db.scalars(select(Finding)).all()
    }

    now_iso = datetime.now(timezone.utc).isoformat()
    next_seq = len(existing_by_fp) + 1

    # Remove stale findings no longer produced ONLY if Open & unreviewed? Keep safe:
    # Update existing findings in-place, preserving manager status, notes, and history.
    for item in all_generated:
        fp = item["fingerprint"]
        ev_items: list[dict[str, Any]] = item.get("evidence_items", [])

        if fp in existing_by_fp:
            fobj = existing_by_fp[fp]
            fobj.engine_source = item["engine_source"]
            fobj.category = item["category"]
            fobj.rule_or_method = item["rule_or_method"]
            fobj.severity = item["severity"]
            fobj.risk_score = item["risk_score"]
            fobj.risk_rationale = item["risk_rationale"]
            fobj.finding_classification = item["finding_classification"]
            fobj.title = item["title"]
            fobj.summary = item["summary"]
            fobj.what_happened = item["what_happened"]
            fobj.why_flagged = item["why_flagged"]
            fobj.comparable_group = item["comparable_group"]
            fobj.recommended_action = item["recommended_action"]
            fobj.analysis_run_id = run_id
            fobj.updated_at = now_iso

            # Refresh evidence items cleanly
            fobj.evidence_items.clear()
            for ev in ev_items:
                fobj.evidence_items.append(
                    FindingEvidence(
                        finding_id=fobj.finding_id,
                        evidence_type=ev["evidence_type"],
                        label=ev["label"],
                        expected_value=ev.get("expected_value"),
                        actual_value=ev.get("actual_value"),
                        metric_value=ev.get("metric_value"),
                        comparison_baseline=ev.get("comparison_baseline"),
                        details_json=ev.get("details_json"),
                    )
                )
        else:
            fid = f"FND{next_seq:06d}"
            next_seq += 1
            fobj = Finding(
                finding_id=fid,
                fingerprint=fp,
                engine_source=item["engine_source"],
                category=item["category"],
                rule_or_method=item["rule_or_method"],
                severity=item["severity"],
                risk_score=item["risk_score"],
                risk_rationale=item["risk_rationale"],
                finding_classification=item["finding_classification"],
                title=item["title"],
                summary=item["summary"],
                what_happened=item["what_happened"],
                why_flagged=item["why_flagged"],
                comparable_group=item["comparable_group"],
                recommended_action=item["recommended_action"],
                transaction_id=item.get("transaction_id"),
                transaction_product_id=item.get("transaction_product_id"),
                store_id=item.get("store_id"),
                advisor_id=item.get("advisor_id"),
                product_type=item.get("product_type"),
                event_date=item.get("event_date"),
                status="Open",
                analysis_run_id=run_id,
                detected_at=now_iso,
                updated_at=now_iso,
            )
            for ev in ev_items:
                fobj.evidence_items.append(
                    FindingEvidence(
                        finding_id=fid,
                        evidence_type=ev["evidence_type"],
                        label=ev["label"],
                        expected_value=ev.get("expected_value"),
                        actual_value=ev.get("actual_value"),
                        metric_value=ev.get("metric_value"),
                        comparison_baseline=ev.get("comparison_baseline"),
                        details_json=ev.get("details_json"),
                    )
                )
            fobj.history.append(
                InvestigationHistory(
                    finding_id=fid,
                    previous_status=None,
                    new_status="Open",
                    changed_by=triggered_by,
                    comment="Initial detection by FairDeal AI engine run.",
                    changed_at=now_iso,
                )
            )
            db.add(fobj)
            existing_by_fp[fp] = fobj

    from app.models.dealership import Transaction
    from sqlalchemy import func

    total_txns = int(db.scalar(select(func.count()).select_from(Transaction)) or 0)
    completed_at = datetime.now(timezone.utc).isoformat()
    run_rec = AnalysisRun(
        run_id=run_id,
        engine_version=ENGINE_VERSION,
        triggered_by=triggered_by,
        total_transactions_scanned=total_txns,
        compliance_findings_count=len(compliance_findings),
        anomaly_findings_count=len(anomaly_findings),
        fairness_findings_count=len(fairness_findings),
        started_at=started_at,
        completed_at=completed_at,
    )
    db.add(run_rec)
    db.commit()
    return run_rec
