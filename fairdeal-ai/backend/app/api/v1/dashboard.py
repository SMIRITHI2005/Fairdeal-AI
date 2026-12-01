"""Overview Command Center dashboard endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.services.dashboard_service import get_dashboard_summary, get_dashboard_trends

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/summary")
def dashboard_summary(db: Session = Depends(get_db)):
    """Return high-signal F&I audit metrics and Priority Investigations."""
    return get_dashboard_summary(db)


@router.get("/trends")
def dashboard_trends(db: Session = Depends(get_db)):
    """Return monthly transaction volume and risk finding trend series."""
    return {"trends": get_dashboard_trends(db)}
