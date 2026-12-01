"""Unit and benchmark tests for Compliance, Anomaly, Fairness, Risk, and Evaluation engines."""

from __future__ import annotations

from pathlib import Path

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.database import Base
from app.engines.fairness_engine import get_fairness_lab_analysis, simulate_fairness_reference_price, wilson_ci
from app.engines.risk_engine import assess_risk
from app.services.analysis_service import run_all_engines_and_persist
from app.services.evaluation_service import evaluate_engines_against_ground_truth
from app.services.finding_service import add_investigation_note, update_finding_status
from app.services.import_service import import_all_dataset_files


@pytest.fixture(scope="module")
def populated_db(tmp_path_factory):
    db_file = tmp_path_factory.mktemp("eng") / "test_engines.db"
    eng = create_engine(f"sqlite:///{db_file.as_posix()}", future=True)
    import app.models  # noqa: F401
    Base.metadata.create_all(bind=eng)
    Session = sessionmaker(bind=eng, autoflush=False, autocommit=False)
    dataset_dir = Path(__file__).resolve().parents[3] / "dataset"
    with Session() as session:
        import_all_dataset_files(session, dataset_dir=dataset_dir, imported_by="pytest")
        yield session
    eng.dispose()


def test_risk_assessment_and_insufficient_evidence():
    r_high = assess_risk("Compliance", "Missing Consent", "Critical", evidence_strength=1.0, magnitude_bonus=5.0)
    assert r_high.severity == "Critical"
    assert r_high.risk_score >= 90.0

    r_insuff = assess_risk("Compliance", "Missing Policy", "High", insufficient_evidence=True)
    assert r_insuff.severity == "Info"
    assert "Insufficient" in r_insuff.finding_classification


def test_wilson_ci_edge_cases():
    low, high = wilson_ci(0, 0)
    assert low == 0.0 and high == 0.0
    low2, high2 = wilson_ci(50, 100)
    assert 39.0 <= low2 <= 41.0 and 59.0 <= high2 <= 61.0


def test_full_engines_evaluation_and_idempotent_rerun(populated_db):
    run1 = run_all_engines_and_persist(populated_db, triggered_by="pytest")
    assert run1.compliance_findings_count > 150
    assert run1.anomaly_findings_count > 10
    assert run1.fairness_findings_count >= 5

    # Benchmark against test_ground_truth.csv (used ONLY for evaluation!)
    gt_path = Path(__file__).resolve().parents[3] / "dataset" / "test_ground_truth.csv"
    eval_res = evaluate_engines_against_ground_truth(populated_db, ground_truth_path=gt_path)
    assert eval_res["available"] is True
    print("\nEngine Evaluation Summary:", eval_res["overall"])
    for eng in eval_res["engines"]:
        print(f"  {eng['engine_name']}: P={eng['precision']}, R={eng['recall']}, F1={eng['f1_score']}, FP={eng['false_positives']}, FN={eng['false_negatives']}")

    assert eval_res["overall"]["precision"] >= 0.85
    assert eval_res["overall"]["recall"] >= 0.85

    # Test manager investigation status update + note persistence across rerun
    from app.models.audit import Finding
    from sqlalchemy import select
    first_f = populated_db.scalar(select(Finding).limit(1))
    assert first_f is not None

    update_finding_status(populated_db, first_f.finding_id, "Under Review", "pytest_mgr", "Inspecting evidence")
    add_investigation_note(populated_db, first_f.finding_id, "pytest_mgr", "Requested original PDF packet")

    # Rerun all engines -> must NOT duplicate findings or overwrite Under Review / notes
    run2 = run_all_engines_and_persist(populated_db, triggered_by="pytest_rerun")
    assert run2.compliance_findings_count == run1.compliance_findings_count

    refetched = populated_db.get(Finding, first_f.finding_id)
    assert refetched.status == "Under Review"
    assert refetched.reviewed_by == "pytest_mgr"
    assert len(refetched.notes) == 1


def test_fairness_lab_and_simulator(populated_db):
    lab = get_fairness_lab_analysis(populated_db, product_type="Extended Warranty", store_id="STORE002", metric="offer_rate")
    assert len(lab["groups"]) >= 3
    assert lab["interpretation"]

    # Small sample safeguard notice must appear for STORE005 + EV/Hybrid + Lease
    lab_s5 = get_fairness_lab_analysis(populated_db, product_type="Extended Warranty", store_id="STORE005", metric="offer_rate")
    assert any(n["sample_size"] < 15 for n in lab_s5["small_sample_notices"])

    sim = simulate_fairness_reference_price(
        populated_db,
        product_type="GAP Insurance",
        reference_price=750.00,
        store_id="STORE001",
        group_by="advisor_id",
    )
    assert sim["is_hypothetical_simulation"] is True
    assert sim["comparable_count"] > 20
    assert sim["after_max_group_gap_pct"] == 0.0
