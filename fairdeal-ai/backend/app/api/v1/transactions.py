"""Paginated transaction and product inspection endpoints."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.dealership import Transaction, TransactionProduct

router = APIRouter(prefix="/transactions", tags=["Transactions"])


@router.get("")
def list_transactions(
    store_id: str | None = None,
    advisor_id: str | None = None,
    financing_type: str | None = None,
    vehicle_category: str | None = None,
    transaction_status: str | None = None,
    search: str | None = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 25,
    db: Session = Depends(get_db),
):
    """Return paginated vehicle purchase transactions."""
    stmt = select(Transaction)
    if store_id:
        stmt = stmt.where(Transaction.store_id == store_id)
    if advisor_id:
        stmt = stmt.where(Transaction.advisor_id == advisor_id)
    if financing_type:
        stmt = stmt.where(Transaction.financing_type == financing_type)
    if vehicle_category:
        stmt = stmt.where(Transaction.vehicle_category == vehicle_category)
    if transaction_status:
        stmt = stmt.where(Transaction.transaction_status == transaction_status)
    if search:
        pat = f"%{search.strip()}%"
        stmt = stmt.where(
            or_(
                Transaction.transaction_id.ilike(pat),
                Transaction.vehicle_make.ilike(pat),
                Transaction.vehicle_model.ilike(pat),
                Transaction.advisor_id.ilike(pat),
            )
        )

    total = int(db.scalar(select(func.count()).select_from(stmt.subquery())) or 0)
    offset = (page - 1) * page_size
    rows = list(
        db.scalars(
            stmt.order_by(Transaction.transaction_date.desc(), Transaction.transaction_id.asc())
            .offset(offset)
            .limit(page_size)
        ).all()
    )
    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "items": [
            {
                "transaction_id": t.transaction_id,
                "customer_id": t.customer_id,
                "transaction_date": t.transaction_date,
                "transaction_time": t.transaction_time,
                "store_id": t.store_id,
                "advisor_id": t.advisor_id,
                "vehicle_make": t.vehicle_make,
                "vehicle_model": t.vehicle_model,
                "vehicle_year": t.vehicle_year,
                "vehicle_category": t.vehicle_category,
                "vehicle_condition": t.vehicle_condition,
                "vehicle_price": t.vehicle_price,
                "down_payment": t.down_payment,
                "financing_type": t.financing_type,
                "loan_amount": t.loan_amount,
                "loan_term_months": t.loan_term_months,
                "interest_rate": t.interest_rate,
                "transaction_status": t.transaction_status,
                "state": t.state,
                "region": t.region,
                "currency": t.currency,
            }
            for t in rows
        ],
    }


@router.get("/{transaction_id}")
def get_transaction(transaction_id: str, db: Session = Depends(get_db)):
    """Return a single vehicle transaction."""
    txn = db.get(Transaction, transaction_id)
    if txn is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Transaction not found.")
    return txn


@router.get("/{transaction_id}/products")
def get_transaction_products(transaction_id: str, db: Session = Depends(get_db)):
    """Return all F&I product evaluations linked to a transaction."""
    txn = db.get(Transaction, transaction_id)
    if txn is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Transaction not found.")
    products = list(
        db.scalars(
            select(TransactionProduct).where(
                TransactionProduct.transaction_id == transaction_id
            )
        ).all()
    )
    return {"transaction_id": transaction_id, "products": products}
