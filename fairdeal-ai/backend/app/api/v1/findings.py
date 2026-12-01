"""Investigation findings, evidence, status workflow, and notes endpoints."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_manager
from app.models.audit import FindingEvidence, ManagerUser
from app.schemas import (
    EvidenceOut,
    FindingDetailResponse,
    FindingNoteCreate,
    FindingStatusUpdate,
    FindingSummaryOut,
    NoteOut,
)
from app.services.finding_service import (
    add_investigation_note,
    get_finding_detail,
    list_findings,
    update_finding_status,
)

router = APIRouter(prefix="/findings", tags=["Investigations"])


@router.get("")
def get_findings(
    category: str | None = None,
    severity: str | None = None,
    status_filter: Annotated[str | None, Query(alias="status")] = None,
    store_id: str | None = None,
    advisor_id: str | None = None,
    search: str | None = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 25,
    db: Session = Depends(get_db),
):
    """List paginated investigation findings."""
    result = list_findings(
        db,
        category=category,
        severity=severity,
        status=status_filter,
        store_id=store_id,
        advisor_id=advisor_id,
        search=search,
        page=page,
        page_size=page_size,
    )
    return {
        "total": result["total"],
        "page": result["page"],
        "page_size": result["page_size"],
        "items": [FindingSummaryOut.model_validate(item) for item in result["items"]],
    }


@router.get("/{finding_id}", response_model=FindingDetailResponse)
def get_finding(finding_id: str, db: Session = Depends(get_db)):
    """Return full Investigation Intelligence detail for a finding."""
    detail = get_finding_detail(db, finding_id)
    if detail is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Finding not found.")
    return detail


@router.get("/{finding_id}/evidence", response_model=list[EvidenceOut])
def get_finding_evidence(finding_id: str, db: Session = Depends(get_db)):
    """Return structured evidence items supporting a finding."""
    rows = list(
        db.scalars(
            select(FindingEvidence).where(FindingEvidence.finding_id == finding_id)
        ).all()
    )
    if not rows:
        detail = get_finding_detail(db, finding_id)
        if detail is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Finding not found.")
    return rows


@router.patch("/{finding_id}/status", response_model=FindingSummaryOut)
def patch_finding_status(
    finding_id: str,
    payload: FindingStatusUpdate,
    db: Session = Depends(get_db),
    current_user: ManagerUser = Depends(get_current_manager),
):
    """Update investigation workflow status (Manager authentication required)."""
    try:
        updated = update_finding_status(
            db,
            finding_id=finding_id,
            new_status=payload.status,
            reviewer=current_user.username,
            comment=payload.comment,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    if updated is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Finding not found.")
    return updated


@router.post("/{finding_id}/notes", response_model=NoteOut, status_code=status.HTTP_201_CREATED)
def post_finding_note(
    finding_id: str,
    payload: FindingNoteCreate,
    db: Session = Depends(get_db),
    current_user: ManagerUser = Depends(get_current_manager),
):
    """Append an investigation note (Manager authentication required)."""
    note = add_investigation_note(
        db,
        finding_id=finding_id,
        author=current_user.username,
        note_text=payload.note_text,
    )
    if note is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Finding not found.")
    return note
