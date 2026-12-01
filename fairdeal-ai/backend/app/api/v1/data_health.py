"""Data Health inspection and controlled CSV import endpoints."""

from __future__ import annotations

import tempfile
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import get_current_manager
from app.models.audit import ManagerUser
from app.services.analysis_service import run_all_engines_and_persist
from app.services.data_health_service import get_data_health_summary, get_import_history
from app.services.import_service import (
    ALLOWED_IMPORT_FILES,
    import_all_dataset_files,
    import_single_csv,
)

router = APIRouter(tags=["Data Health"])


@router.get("/data-health")
def read_data_health(db: Session = Depends(get_db)):
    """Return dataset validation status, file record counts, and integrity checks."""
    return get_data_health_summary(db)


@router.get("/data/import-history")
def read_import_history(db: Session = Depends(get_db)):
    """Return chronological CSV import audit log."""
    rows = get_import_history(db)
    return {
        "items": [
            {
                "import_id": r.import_id,
                "file_name": r.file_name,
                "records_in_file": r.records_in_file,
                "records_inserted": r.records_inserted,
                "records_skipped_existing": r.records_skipped_existing,
                "missing_values_count": r.missing_values_count,
                "duplicate_ids_count": r.duplicate_ids_count,
                "integrity_errors_count": r.integrity_errors_count,
                "validation_status": r.validation_status,
                "validation_summary": r.validation_summary,
                "imported_by": r.imported_by,
                "imported_at": r.imported_at,
            }
            for r in rows
        ]
    }


@router.post("/data/import")
async def import_data(
    target_file: str | None = Form(default=None),
    rerun_engines: bool = Form(default=True),
    uploaded_file: UploadFile | None = File(default=None),
    db: Session = Depends(get_db),
    current_user: ManagerUser = Depends(get_current_manager),
):
    """
    Controlled, idempotent CSV import (Manager authentication required).

    - Without uploaded_file: imports recognized CSVs from configured DATASET_DIR.
    - With uploaded_file: validates filename, .csv extension, and max size before importing.
    Never silently replaces existing database records.
    """
    settings = get_settings()

    if uploaded_file is not None:
        safe_name = Path(uploaded_file.filename or "").name
        if not safe_name.lower().endswith(".csv"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only .csv files are permitted for upload.",
            )
        spec_key = target_file or safe_name
        if spec_key not in ALLOWED_IMPORT_FILES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported dataset target '{spec_key}'. Allowed: {sorted(ALLOWED_IMPORT_FILES)}",
            )

        raw_bytes = await uploaded_file.read()
        if len(raw_bytes) > settings.max_upload_bytes:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f"File exceeds maximum allowed upload size ({settings.max_upload_bytes} bytes).",
            )

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_csv = Path(tmpdir) / spec_key
            tmp_csv.write_bytes(raw_bytes)
            hist = import_single_csv(
                db, tmp_csv, ALLOWED_IMPORT_FILES[spec_key], imported_by=current_user.username
            )
        histories = [hist]
    else:
        histories = import_all_dataset_files(db, imported_by=current_user.username)

    run_summary = None
    if rerun_engines:
        run_rec = run_all_engines_and_persist(db, triggered_by=current_user.username)
        run_summary = {
            "run_id": run_rec.run_id,
            "compliance_findings_count": run_rec.compliance_findings_count,
            "anomaly_findings_count": run_rec.anomaly_findings_count,
            "fairness_findings_count": run_rec.fairness_findings_count,
        }

    return {
        "imported_files": [
            {
                "file_name": h.file_name,
                "records_inserted": h.records_inserted,
                "records_skipped_existing": h.records_skipped_existing,
                "validation_status": h.validation_status,
                "validation_summary": h.validation_summary,
            }
            for h in histories
        ],
        "analysis_run": run_summary,
    }
