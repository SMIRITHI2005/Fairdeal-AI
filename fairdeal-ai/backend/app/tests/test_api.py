"""End-to-end API, authentication, security, and workflow tests."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.database import Base, get_db
from app.core.security import hash_password
from app.main import create_app
from app.models.audit import ManagerUser
from app.services.analysis_service import run_all_engines_and_persist
from app.services.import_service import import_all_dataset_files


@pytest.fixture(scope="module")
def api_client(tmp_path_factory):
    db_file = tmp_path_factory.mktemp("api") / "test_api.db"
    eng = create_engine(
        f"sqlite:///{db_file.as_posix()}",
        connect_args={"check_same_thread": False},
        future=True,
    )
    import app.models  # noqa: F401
    Base.metadata.create_all(bind=eng)
    TestSession = sessionmaker(bind=eng, autoflush=False, autocommit=False, expire_on_commit=False)

    dataset_dir = Path(__file__).resolve().parents[3] / "dataset"
    with TestSession() as db:
        db.add(
            ManagerUser(
                username="test_mgr",
                full_name="Test Manager",
                role="Compliance Director",
                password_hash=hash_password("TestSecret#99"),
                created_at=datetime.now(timezone.utc).isoformat(),
            )
        )
        db.commit()
        import_all_dataset_files(db, dataset_dir=dataset_dir, imported_by="pytest")
        run_all_engines_and_persist(db, triggered_by="pytest")

    app = create_app(run_bootstrap=False)

    def override_get_db():
        with TestSession() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()
    eng.dispose()


def test_health_and_dashboard_endpoints(api_client):
    r_health = api_client.get("/api/v1/health")
    assert r_health.status_code == 200
    assert r_health.json()["status"] == "ok"

    r_sum = api_client.get("/api/v1/dashboard/summary")
    assert r_sum.status_code == 200
    data = r_sum.json()
    assert data["total_transactions_analysed"] == 5000
    assert data["findings_requiring_attention"] > 150
    assert len(data["priority_investigations"]) > 0

    r_trends = api_client.get("/api/v1/dashboard/trends")
    assert r_trends.status_code == 200
    assert len(r_trends.json()["trends"]) == 14


def test_auth_protection_and_investigation_workflow(api_client):
    r_list = api_client.get("/api/v1/findings?page=1&page_size=5")
    assert r_list.status_code == 200
    first_fid = r_list.json()["items"][0]["finding_id"]

    # Unauthenticated mutation must fail with 401
    r_unauth = api_client.patch(
        f"/api/v1/findings/{first_fid}/status",
        json={"status": "Under Review"},
    )
    assert r_unauth.status_code == 401

    # Invalid password must fail with 401
    r_bad_login = api_client.post(
        "/api/v1/auth/login",
        json={"username": "test_mgr", "password": "wrong_password"},
    )
    assert r_bad_login.status_code == 401

    # Valid login issues JWT
    r_login = api_client.post(
        "/api/v1/auth/login",
        json={"username": "test_mgr", "password": "TestSecret#99"},
    )
    assert r_login.status_code == 200
    token = r_login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Update status and add note
    r_patch = api_client.patch(
        f"/api/v1/findings/{first_fid}/status",
        json={"status": "Under Review", "comment": "Reviewing deal folder"},
        headers=headers,
    )
    assert r_patch.status_code == 200
    assert r_patch.json()["status"] == "Under Review"

    r_note = api_client.post(
        f"/api/v1/findings/{first_fid}/notes",
        json={"note_text": "Contacted F&I Director for signed disclosure"},
        headers=headers,
    )
    assert r_note.status_code == 201

    r_detail = api_client.get(f"/api/v1/findings/{first_fid}")
    assert r_detail.status_code == 200
    detail = r_detail.json()["finding"]
    assert detail["status"] == "Under Review"
    assert len(detail["notes"]) == 1
    assert len(detail["history"]) >= 2


def test_fairness_simulator_transactions_and_security(api_client):
    r_sim = api_client.post(
        "/api/v1/analytics/fairness/simulate",
        json={"product_type": "Extended Warranty", "reference_price": 2100.0, "group_by": "advisor_id"},
    )
    assert r_sim.status_code == 200
    sim = r_sim.json()
    assert sim["is_hypothetical_simulation"] is True
    assert sim["comparable_count"] > 100

    r_txns = api_client.get("/api/v1/transactions?page=1&page_size=10")
    assert r_txns.status_code == 200
    assert r_txns.json()["total"] == 5000

    # Authenticated upload check: reject non-CSV file extension
    token = api_client.post(
        "/api/v1/auth/login",
        json={"username": "test_mgr", "password": "TestSecret#99"},
    ).json()["access_token"]
    r_bad_upload = api_client.post(
        "/api/v1/data/import",
        files={"uploaded_file": ("malware.exe", b"MZ", "application/octet-stream")},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r_bad_upload.status_code == 400
