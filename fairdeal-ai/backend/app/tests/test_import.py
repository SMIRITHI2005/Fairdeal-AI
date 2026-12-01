"""Unit and integration tests for idempotent CSV import and data health reporting."""

from __future__ import annotations

from pathlib import Path

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.database import Base
from app.services.data_health_service import get_data_health_summary
from app.services.import_service import import_all_dataset_files


@pytest.fixture()
def test_db_session(tmp_path):
    db_file = tmp_path / "test_import.db"
    eng = create_engine(f"sqlite:///{db_file.as_posix()}", future=True)
    import app.models  # noqa: F401
    Base.metadata.create_all(bind=eng)
    Session = sessionmaker(bind=eng, autoflush=False, autocommit=False)
    with Session() as session:
        yield session
    eng.dispose()


def test_idempotent_csv_import_and_health(test_db_session):
    dataset_dir = Path(__file__).resolve().parents[3] / "dataset"
    assert dataset_dir.exists()

    first_run = import_all_dataset_files(test_db_session, dataset_dir=dataset_dir, imported_by="pytest")
    assert len(first_run) == 9
    by_file = {r.file_name: r for r in first_run}
    assert by_file["stores.csv"].records_inserted == 5
    assert by_file["advisors.csv"].records_inserted == 25
    assert by_file["transactions.csv"].records_inserted == 5000
    assert by_file["transaction_products.csv"].records_inserted == 14120

    # Second import of identical dataset must skip all existing rows and insert 0 duplicates
    second_run = import_all_dataset_files(test_db_session, dataset_dir=dataset_dir, imported_by="pytest")
    by_file_2 = {r.file_name: r for r in second_run}
    assert by_file_2["transactions.csv"].records_inserted == 0
    assert by_file_2["transactions.csv"].records_skipped_existing == 5000
    assert by_file_2["transaction_products.csv"].records_inserted == 0
    assert by_file_2["transaction_products.csv"].records_skipped_existing == 14120

    health = get_data_health_summary(test_db_session)
    assert health["referential_integrity_checks"]["orphan_transaction_products"] == 0
    assert health["referential_integrity_checks"]["orphan_consent_disclosures"] == 0
    assert health["referential_integrity_checks"]["orphan_exception_approvals"] == 0
    assert health["ground_truth_excluded_from_engines"] is True
