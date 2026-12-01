"""Data Health inspection and validation status reporting."""

from __future__ import annotations

from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.audit import DataImportHistory
from app.models.dealership import (
    Advisor,
    AdvisorMonthlyPerformance,
    ConsentDisclosure,
    Customer,
    DealershipPolicy,
    ExceptionApproval,
    Store,
    Transaction,
    TransactionProduct,
)

TABLE_MODELS = [
    ("stores.csv", Store),
    ("advisors.csv", Advisor),
    ("customers.csv", Customer),
    ("dealership_policies.csv", DealershipPolicy),
    ("transactions.csv", Transaction),
    ("transaction_products.csv", TransactionProduct),
    ("consent_disclosures.csv", ConsentDisclosure),
    ("exception_approvals.csv", ExceptionApproval),
    ("advisor_monthly_performance.csv", AdvisorMonthlyPerformance),
]


def get_data_health_summary(db: Session) -> dict[str, Any]:
    """Return live database counts, latest import status per file, and referential integrity checks."""
    settings = get_settings()
    latest_by_file: dict[str, DataImportHistory] = {}
    all_history = db.scalars(
        select(DataImportHistory).order_by(DataImportHistory.imported_at.desc())
    ).all()
    for item in all_history:
        if item.file_name not in latest_by_file:
            latest_by_file[item.file_name] = item

    files_summary: list[dict[str, Any]] = []
    total_missing = 0
    total_duplicates = 0
    total_integrity_errors = 0
    last_import_at: str | None = all_history[0].imported_at if all_history else None

    for fname, model_cls in TABLE_MODELS:
        row_count = int(db.scalar(select(func.count()).select_from(model_cls)) or 0)
        hist = latest_by_file.get(fname)
        missing_cnt = hist.missing_values_count if hist else 0
        dup_cnt = hist.duplicate_ids_count if hist else 0
        err_cnt = hist.integrity_errors_count if hist else 0
        total_missing += missing_cnt
        total_duplicates += dup_cnt
        total_integrity_errors += err_cnt

        files_summary.append(
            {
                "file_name": fname,
                "records_in_db": row_count,
                "records_in_last_file": hist.records_in_file if hist else 0,
                "records_inserted_last_run": hist.records_inserted if hist else 0,
                "records_skipped_last_run": hist.records_skipped_existing if hist else 0,
                "missing_values_count": missing_cnt,
                "duplicate_ids_count": dup_cnt,
                "integrity_errors_count": err_cnt,
                "validation_status": hist.validation_status if hist else "Not Imported",
                "validation_summary": hist.validation_summary if hist else "No import executed yet.",
                "last_imported_at": hist.imported_at if hist else None,
                "file_present_on_disk": (settings.dataset_dir / fname).exists(),
            }
        )

    # Live referential integrity audit directly on SQLite tables
    orphan_tp = int(
        db.scalar(
            select(func.count())
            .select_from(TransactionProduct)
            .where(~TransactionProduct.transaction_id.in_(select(Transaction.transaction_id)))
        )
        or 0
    )
    orphan_consent = int(
        db.scalar(
            select(func.count())
            .select_from(ConsentDisclosure)
            .where(
                ~ConsentDisclosure.transaction_product_id.in_(
                    select(TransactionProduct.transaction_product_id)
                )
            )
        )
        or 0
    )
    orphan_exc = int(
        db.scalar(
            select(func.count())
            .select_from(ExceptionApproval)
            .where(
                ~ExceptionApproval.transaction_product_id.in_(
                    select(TransactionProduct.transaction_product_id)
                )
            )
        )
        or 0
    )
    live_integrity_issues = orphan_tp + orphan_consent + orphan_exc

    overall_status = "Healthy"
    if sum(f["records_in_db"] for f in files_summary) == 0:
        overall_status = "Empty"
    elif live_integrity_issues > 0 or total_integrity_errors > 0:
        overall_status = "Warnings Detected"

    return {
        "overall_status": overall_status,
        "last_import_at": last_import_at,
        "total_records_in_db": sum(f["records_in_db"] for f in files_summary),
        "total_missing_values": total_missing,
        "total_duplicate_ids": total_duplicates,
        "total_integrity_errors": total_integrity_errors + live_integrity_issues,
        "referential_integrity_checks": {
            "orphan_transaction_products": orphan_tp,
            "orphan_consent_disclosures": orphan_consent,
            "orphan_exception_approvals": orphan_exc,
        },
        "ground_truth_excluded_from_engines": True,
        "files": files_summary,
    }


def get_import_history(db: Session, limit: int = 50) -> list[DataImportHistory]:
    """Return chronological import log entries."""
    return list(
        db.scalars(
            select(DataImportHistory)
            .order_by(DataImportHistory.imported_at.desc())
            .limit(limit)
        ).all()
    )
