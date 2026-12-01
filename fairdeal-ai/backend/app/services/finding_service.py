"""Investigation query, evidence retrieval, status transition, and notes service."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.models.audit import Finding, InvestigationHistory, InvestigationNote
from app.models.dealership import (
    Advisor,
    ConsentDisclosure,
    DealershipPolicy,
    ExceptionApproval,
    Store,
    Transaction,
    TransactionProduct,
)

VALID_STATUSES = {"Open", "Under Review", "Resolved", "Dismissed"}


def list_findings(
    db: Session,
    category: str | None = None,
    severity: str | None = None,
    status: str | None = None,
    store_id: str | None = None,
    advisor_id: str | None = None,
    search: str | None = None,
    page: int = 1,
    page_size: int = 25,
) -> dict[str, Any]:
    """Return paginated, filtered findings ordered by risk_score descending."""
    stmt = select(Finding)
    if category and category != "All":
        stmt = stmt.where(Finding.category == category)
    if severity and severity != "All":
        stmt = stmt.where(Finding.severity == severity)
    if status and status != "All":
        stmt = stmt.where(Finding.status == status)
    if store_id:
        stmt = stmt.where(Finding.store_id == store_id)
    if advisor_id:
        stmt = stmt.where(Finding.advisor_id == advisor_id)
    if search:
        pattern = f"%{search.strip()}%"
        stmt = stmt.where(
            or_(
                Finding.title.ilike(pattern),
                Finding.summary.ilike(pattern),
                Finding.finding_id.ilike(pattern),
                Finding.transaction_id.ilike(pattern),
                Finding.advisor_id.ilike(pattern),
                Finding.rule_or_method.ilike(pattern),
            )
        )

    count_stmt = select(func.count()).select_from(stmt.subquery())
    total = int(db.scalar(count_stmt) or 0)

    offset = max(0, (page - 1) * page_size)
    rows = list(
        db.scalars(
            stmt.order_by(Finding.risk_score.desc(), Finding.finding_id.asc())
            .offset(offset)
            .limit(page_size)
        ).all()
    )

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "items": rows,
    }


def get_finding_detail(db: Session, finding_id: str) -> dict[str, Any] | None:
    """Return complete Investigation Intelligence bundle for one finding."""
    finding = db.scalar(
        select(Finding)
        .options(
            selectinload(Finding.evidence_items),
            selectinload(Finding.notes),
            selectinload(Finding.history),
        )
        .where(Finding.finding_id == finding_id)
    )
    if finding is None:
        return None

    context: dict[str, Any] = {}
    if finding.store_id:
        st = db.get(Store, finding.store_id)
        if st:
            context["store"] = {
                "store_id": st.store_id,
                "store_name": st.store_name,
                "region": st.region,
                "state": st.state,
            }
    if finding.advisor_id:
        adv = db.get(Advisor, finding.advisor_id)
        if adv:
            context["advisor"] = {
                "advisor_id": adv.advisor_id,
                "advisor_name": adv.advisor_name,
                "advisor_role": adv.advisor_role,
                "experience_years": adv.experience_years,
                "training_completed": adv.training_completed,
            }
    if finding.transaction_id:
        txn = db.get(Transaction, finding.transaction_id)
        if txn:
            context["transaction"] = {
                "transaction_id": txn.transaction_id,
                "transaction_date": txn.transaction_date,
                "vehicle": f"{txn.vehicle_year} {txn.vehicle_make} {txn.vehicle_model} ({txn.vehicle_condition})",
                "vehicle_category": txn.vehicle_category,
                "vehicle_price": txn.vehicle_price,
                "financing_type": txn.financing_type,
                "loan_amount": txn.loan_amount,
                "loan_term_months": txn.loan_term_months,
                "transaction_status": txn.transaction_status,
            }
    if finding.transaction_product_id:
        tp = db.get(TransactionProduct, finding.transaction_product_id)
        if tp:
            context["transaction_product"] = {
                "transaction_product_id": tp.transaction_product_id,
                "product_id": tp.product_id,
                "product_type": tp.product_type,
                "product_status": tp.product_status,
                "eligibility_status": tp.eligibility_status,
                "eligibility_reason": tp.eligibility_reason,
                "product_price": tp.product_price,
                "approved_price": tp.approved_price,
                "coverage_level": tp.coverage_level,
                "coverage_term_months": tp.coverage_term_months,
                "cancellation_status": tp.cancellation_status,
                "refund_amount": tp.refund_amount,
            }
            cns = db.scalar(
                select(ConsentDisclosure).where(
                    ConsentDisclosure.transaction_product_id == tp.transaction_product_id
                )
            )
            if cns:
                context["consent_disclosure"] = {
                    "consent_record_id": cns.consent_record_id,
                    "consent_status": cns.consent_status,
                    "consent_timestamp": cns.consent_timestamp,
                    "disclosure_status": cns.disclosure_status,
                    "disclosure_timestamp": cns.disclosure_timestamp,
                    "document_reference": cns.document_reference,
                    "digital_signature_status": cns.digital_signature_status,
                    "documentation_status": cns.documentation_status,
                }
            excs = list(
                db.scalars(
                    select(ExceptionApproval).where(
                        ExceptionApproval.transaction_product_id == tp.transaction_product_id
                    )
                ).all()
            )
            if excs:
                context["exception_approvals"] = [
                    {
                        "exception_id": ex.exception_id,
                        "exception_type": ex.exception_type,
                        "requested_price": ex.requested_price,
                        "approved_price": ex.approved_price,
                        "approval_status": ex.approval_status,
                        "rejection_reason": ex.rejection_reason,
                    }
                    for ex in excs
                ]
            if finding.store_id and finding.event_date:
                pol = db.scalar(
                    select(DealershipPolicy).where(
                        DealershipPolicy.store_id == finding.store_id,
                        DealershipPolicy.product_type == tp.product_type,
                        DealershipPolicy.effective_from <= finding.event_date,
                        DealershipPolicy.effective_to >= finding.event_date,
                    )
                )
                if pol:
                    context["applicable_policy"] = {
                        "policy_id": pol.policy_id,
                        "policy_version": pol.policy_version,
                        "approved_price_range": pol.approved_price_range,
                        "approval_threshold": pol.approval_threshold,
                        "consent_required": pol.consent_required,
                        "disclosure_required": pol.disclosure_required,
                    }

    return {"finding": finding, "context": context}


def update_finding_status(
    db: Session,
    finding_id: str,
    new_status: str,
    reviewer: str,
    comment: str | None = None,
) -> Finding | None:
    """Transition finding workflow status and append audit history."""
    if new_status not in VALID_STATUSES:
        raise ValueError(f"Invalid status {new_status!r}. Must be one of {sorted(VALID_STATUSES)}.")

    finding = db.get(Finding, finding_id)
    if finding is None:
        return None

    now_iso = datetime.now(timezone.utc).isoformat()
    prev = finding.status
    finding.status = new_status
    finding.reviewed_by = reviewer
    finding.reviewed_at = now_iso
    finding.updated_at = now_iso

    db.add(
        InvestigationHistory(
            finding_id=finding.finding_id,
            previous_status=prev,
            new_status=new_status,
            changed_by=reviewer,
            comment=comment or f"Status updated from {prev} to {new_status}",
            changed_at=now_iso,
        )
    )
    db.commit()
    db.refresh(finding)
    return finding


def add_investigation_note(
    db: Session,
    finding_id: str,
    author: str,
    note_text: str,
) -> InvestigationNote | None:
    """Append a manager investigation note to a finding."""
    finding = db.get(Finding, finding_id)
    if finding is None:
        return None

    now_iso = datetime.now(timezone.utc).isoformat()
    note = InvestigationNote(
        finding_id=finding_id,
        author=author,
        note_text=note_text.strip(),
        created_at=now_iso,
    )
    finding.updated_at = now_iso
    db.add(note)
    db.commit()
    db.refresh(note)
    return note
