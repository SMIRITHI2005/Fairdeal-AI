"""Idempotent CSV validation and import service for FairDeal AI."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd
from sqlalchemy import select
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

IMPORT_SPECS: list[dict[str, Any]] = [
    {
        "file_name": "stores.csv",
        "model": Store,
        "pk": "store_id",
        "bool_cols": ["active_status"],
        "int_cols": ["monthly_transaction_capacity"],
        "float_cols": [],
        "nullable_cols": [],
        "fk_checks": [],
    },
    {
        "file_name": "advisors.csv",
        "model": Advisor,
        "pk": "advisor_id",
        "bool_cols": ["training_completed"],
        "int_cols": ["experience_years"],
        "float_cols": [],
        "nullable_cols": ["compliance_training_date"],
        "fk_checks": [("store_id", Store, "store_id")],
    },
    {
        "file_name": "customers.csv",
        "model": Customer,
        "pk": "customer_id",
        "bool_cols": ["first_time_buyer", "returning_customer"],
        "int_cols": ["customer_relationship_duration"],
        "float_cols": [],
        "nullable_cols": [],
        "fk_checks": [],
    },
    {
        "file_name": "dealership_policies.csv",
        "model": DealershipPolicy,
        "pk": "policy_id",
        "bool_cols": ["approval_required", "consent_required", "disclosure_required"],
        "int_cols": [],
        "float_cols": ["minimum_price", "maximum_price", "approval_threshold"],
        "nullable_cols": [],
        "fk_checks": [("store_id", Store, "store_id")],
    },
    {
        "file_name": "transactions.csv",
        "model": Transaction,
        "pk": "transaction_id",
        "bool_cols": [],
        "int_cols": ["vehicle_year", "loan_term_months"],
        "float_cols": ["vehicle_price", "down_payment", "loan_amount", "interest_rate"],
        "nullable_cols": [],
        "fk_checks": [
            ("customer_id", Customer, "customer_id"),
            ("store_id", Store, "store_id"),
            ("advisor_id", Advisor, "advisor_id"),
        ],
    },
    {
        "file_name": "transaction_products.csv",
        "model": TransactionProduct,
        "pk": "transaction_product_id",
        "bool_cols": [
            "product_offered",
            "product_purchased",
            "product_declined",
            "product_not_offered",
        ],
        "int_cols": ["coverage_term_months"],
        "float_cols": ["product_price", "approved_price", "base_product_cost", "refund_amount"],
        "nullable_cols": ["offer_date", "product_price", "approved_price", "cancellation_date"],
        "fk_checks": [("transaction_id", Transaction, "transaction_id")],
    },
    {
        "file_name": "consent_disclosures.csv",
        "model": ConsentDisclosure,
        "pk": "consent_record_id",
        "bool_cols": [],
        "int_cols": [],
        "float_cols": [],
        "nullable_cols": ["consent_timestamp", "disclosure_timestamp", "document_reference"],
        "fk_checks": [("transaction_product_id", TransactionProduct, "transaction_product_id")],
    },
    {
        "file_name": "exception_approvals.csv",
        "model": ExceptionApproval,
        "pk": "exception_id",
        "bool_cols": [],
        "int_cols": [],
        "float_cols": ["requested_price", "approved_price"],
        "nullable_cols": ["approved_price", "approved_by", "approval_timestamp", "rejection_reason"],
        "fk_checks": [
            ("transaction_product_id", TransactionProduct, "transaction_product_id"),
            ("requested_by", Advisor, "advisor_id"),
        ],
    },
    {
        "file_name": "advisor_monthly_performance.csv",
        "model": AdvisorMonthlyPerformance,
        "pk": "performance_id",
        "bool_cols": [],
        "int_cols": ["total_transactions", "eligible_transactions", "products_offered", "products_purchased"],
        "float_cols": [
            "total_product_revenue",
            "average_product_price",
            "gap_offer_rate",
            "gap_purchase_rate",
            "warranty_offer_rate",
            "warranty_purchase_rate",
        ],
        "nullable_cols": [],
        "fk_checks": [
            ("advisor_id", Advisor, "advisor_id"),
            ("store_id", Store, "store_id"),
        ],
    },
]

ALLOWED_IMPORT_FILES = {spec["file_name"]: spec for spec in IMPORT_SPECS}


def _parse_bool(val: Any) -> bool:
    if isinstance(val, bool):
        return val
    s = str(val).strip().lower()
    if s in ("true", "1", "yes"):
        return True
    if s in ("false", "0", "no"):
        return False
    raise ValueError(f"Invalid boolean value: {val!r}")


def _resolve_safe_dataset_file(dataset_dir: Path, file_name: str) -> Path:
    """Resolve file strictly inside dataset_dir to block path traversal."""
    base = dataset_dir.resolve()
    target = (base / file_name).resolve()
    if not target.is_relative_to(base):
        raise ValueError(f"Unsafe file path rejected: {file_name}")
    return target


def _clean_row_dict(raw: dict[str, Any], spec: dict[str, Any]) -> dict[str, Any]:
    cleaned: dict[str, Any] = {}
    for col, val in raw.items():
        if val is None or (isinstance(val, str) and val.strip() == ""):
            cleaned[col] = None
            continue
        if col in spec["bool_cols"]:
            cleaned[col] = _parse_bool(val)
        elif col in spec["int_cols"]:
            cleaned[col] = int(float(val))
        elif col in spec["float_cols"]:
            cleaned[col] = float(val)
        else:
            cleaned[col] = str(val)
    return cleaned


def import_single_csv(
    db: Session,
    csv_path: Path,
    spec: dict[str, Any],
    imported_by: str = "system",
) -> DataImportHistory:
    """Validate and idempotently import a single CSV file into its SQLAlchemy model."""
    now_iso = datetime.now(timezone.utc).isoformat()
    file_name = spec["file_name"]

    if not csv_path.exists():
        history = DataImportHistory(
            import_id=f"IMP-{uuid.uuid4().hex[:10].upper()}",
            file_name=file_name,
            source_path=str(csv_path.name),
            records_in_file=0,
            records_inserted=0,
            records_skipped_existing=0,
            missing_values_count=0,
            duplicate_ids_count=0,
            integrity_errors_count=1,
            validation_status="Missing File",
            validation_summary=f"Expected dataset file {file_name} was not found.",
            imported_by=imported_by,
            imported_at=now_iso,
        )
        db.add(history)
        db.commit()
        return history

    # keep_default_na=False preserves literal strings such as "None" while keeping "" identifiable
    df = pd.read_csv(csv_path, dtype=str, keep_default_na=False)
    model_cls = spec["model"]
    pk_col = spec["pk"]
    expected_cols = [c.name for c in model_cls.__table__.columns]

    missing_cols = [c for c in expected_cols if c not in df.columns]
    if missing_cols:
        history = DataImportHistory(
            import_id=f"IMP-{uuid.uuid4().hex[:10].upper()}",
            file_name=file_name,
            source_path=file_name,
            records_in_file=len(df),
            records_inserted=0,
            records_skipped_existing=0,
            missing_values_count=0,
            duplicate_ids_count=0,
            integrity_errors_count=len(missing_cols),
            validation_status="Schema Error",
            validation_summary=f"Missing required columns: {', '.join(missing_cols)}",
            imported_by=imported_by,
            imported_at=now_iso,
        )
        db.add(history)
        db.commit()
        return history

    df = df[expected_cols]

    # Count empty cells (and distinguish unexpected vs nullable fields)
    empty_mask = df.apply(lambda s: s.str.strip() == "")
    total_missing_cells = int(empty_mask.sum().sum())
    unexpected_missing = 0
    for col in expected_cols:
        if col not in spec["nullable_cols"]:
            unexpected_missing += int(empty_mask[col].sum())

    # Duplicate PK detection inside CSV
    dup_mask = df[pk_col].duplicated(keep="first")
    duplicate_ids_count = int(dup_mask.sum())
    if duplicate_ids_count > 0:
        df = df[~dup_mask]

    # Existing PKs in database (for idempotent import)
    pk_attr = getattr(model_cls, pk_col)
    existing_pks = set(db.scalars(select(pk_attr)).all())

    # Pre-fetch valid foreign-key sets from DB
    valid_fk_sets: dict[str, set[str]] = {}
    for fk_col, ref_model, ref_pk in spec["fk_checks"]:
        ref_attr = getattr(ref_model, ref_pk)
        valid_fk_sets[fk_col] = set(db.scalars(select(ref_attr)).all())

    inserted_rows: list[dict[str, Any]] = []
    skipped_existing = 0
    integrity_errors = unexpected_missing

    for record in df.to_dict(orient="records"):
        pk_val = str(record[pk_col]).strip()
        if pk_val in existing_pks:
            skipped_existing += 1
            continue

        # Validate foreign keys
        fk_valid = True
        for fk_col, _, _ in spec["fk_checks"]:
            fk_val = str(record[fk_col]).strip()
            if fk_val not in valid_fk_sets[fk_col]:
                fk_valid = False
                integrity_errors += 1
                break
        if not fk_valid:
            continue

        try:
            cleaned = _clean_row_dict(record, spec)
            inserted_rows.append(cleaned)
            existing_pks.add(pk_val)
        except (ValueError, TypeError):
            integrity_errors += 1

    if inserted_rows:
        db.bulk_insert_mappings(model_cls, inserted_rows)

    status_str = "Valid"
    if integrity_errors > 0 or duplicate_ids_count > 0:
        status_str = "Completed with Warnings"

    summary = (
        f"Processed {len(df) + duplicate_ids_count} rows: inserted {len(inserted_rows)}, "
        f"skipped {skipped_existing} existing, structural/empty cells={total_missing_cells}, "
        f"unexpected missing={unexpected_missing}, duplicates={duplicate_ids_count}, "
        f"FK/parse errors={integrity_errors - unexpected_missing}."
    )

    history = DataImportHistory(
        import_id=f"IMP-{uuid.uuid4().hex[:10].upper()}",
        file_name=file_name,
        source_path=file_name,
        records_in_file=len(df) + duplicate_ids_count,
        records_inserted=len(inserted_rows),
        records_skipped_existing=skipped_existing,
        missing_values_count=total_missing_cells,
        duplicate_ids_count=duplicate_ids_count,
        integrity_errors_count=integrity_errors,
        validation_status=status_str,
        validation_summary=summary,
        imported_by=imported_by,
        imported_at=now_iso,
    )
    db.add(history)
    db.commit()
    return history


def import_all_dataset_files(
    db: Session,
    dataset_dir: Path | None = None,
    imported_by: str = "system",
) -> list[DataImportHistory]:
    """Import all recognized dataset CSVs in dependency order without duplicating existing rows."""
    target_dir = dataset_dir or get_settings().dataset_dir
    results: list[DataImportHistory] = []
    for spec in IMPORT_SPECS:
        csv_path = _resolve_safe_dataset_file(target_dir, spec["file_name"])
        results.append(import_single_csv(db, csv_path, spec, imported_by=imported_by))
    return results
