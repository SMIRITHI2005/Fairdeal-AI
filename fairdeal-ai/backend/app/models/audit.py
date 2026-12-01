"""SQLAlchemy ORM models for analytical findings, investigation workflow, import history, and users."""

from __future__ import annotations

from sqlalchemy import Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Finding(Base):
    __tablename__ = "findings"

    finding_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    # Deterministic key prevents duplicate findings across engine reruns while preserving manager reviews
    fingerprint: Mapped[str] = mapped_column(String(160), unique=True, nullable=False, index=True)
    engine_source: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(30), nullable=False, index=True)
    rule_or_method: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    severity: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    risk_score: Mapped[float] = mapped_column(Float, nullable=False, index=True)
    risk_rationale: Mapped[str] = mapped_column(Text, nullable=False)
    finding_classification: Mapped[str] = mapped_column(String(60), nullable=False)

    title: Mapped[str] = mapped_column(String(200), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    what_happened: Mapped[str] = mapped_column(Text, nullable=False)
    why_flagged: Mapped[str] = mapped_column(Text, nullable=False)
    comparable_group: Mapped[str | None] = mapped_column(Text, nullable=True)
    recommended_action: Mapped[str] = mapped_column(Text, nullable=False)

    transaction_id: Mapped[str | None] = mapped_column(String(20), nullable=True, index=True)
    transaction_product_id: Mapped[str | None] = mapped_column(String(20), nullable=True, index=True)
    store_id: Mapped[str | None] = mapped_column(String(20), nullable=True, index=True)
    advisor_id: Mapped[str | None] = mapped_column(String(20), nullable=True, index=True)
    product_type: Mapped[str | None] = mapped_column(String(60), nullable=True, index=True)
    event_date: Mapped[str | None] = mapped_column(String(10), nullable=True, index=True)

    # Manager workflow state — preserved across engine reruns
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="Open", index=True)
    reviewed_by: Mapped[str | None] = mapped_column(String(80), nullable=True)
    reviewed_at: Mapped[str | None] = mapped_column(String(30), nullable=True)

    analysis_run_id: Mapped[str] = mapped_column(String(32), nullable=False)
    detected_at: Mapped[str] = mapped_column(String(30), nullable=False)
    updated_at: Mapped[str] = mapped_column(String(30), nullable=False)

    evidence_items: Mapped[list["FindingEvidence"]] = relationship(
        back_populates="finding", cascade="all, delete-orphan"
    )
    notes: Mapped[list["InvestigationNote"]] = relationship(
        back_populates="finding", cascade="all, delete-orphan"
    )
    history: Mapped[list["InvestigationHistory"]] = relationship(
        back_populates="finding", cascade="all, delete-orphan"
    )


class FindingEvidence(Base):
    __tablename__ = "finding_evidence"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    finding_id: Mapped[str] = mapped_column(
        String(32), ForeignKey("findings.finding_id", ondelete="CASCADE"), nullable=False, index=True
    )
    evidence_type: Mapped[str] = mapped_column(String(50), nullable=False)
    label: Mapped[str] = mapped_column(String(120), nullable=False)
    expected_value: Mapped[str | None] = mapped_column(Text, nullable=True)
    actual_value: Mapped[str | None] = mapped_column(Text, nullable=True)
    metric_value: Mapped[str | None] = mapped_column(String(80), nullable=True)
    comparison_baseline: Mapped[str | None] = mapped_column(Text, nullable=True)
    details_json: Mapped[str | None] = mapped_column(Text, nullable=True)

    finding: Mapped["Finding"] = relationship(back_populates="evidence_items")


class InvestigationNote(Base):
    __tablename__ = "investigation_notes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    finding_id: Mapped[str] = mapped_column(
        String(32), ForeignKey("findings.finding_id", ondelete="CASCADE"), nullable=False, index=True
    )
    author: Mapped[str] = mapped_column(String(80), nullable=False)
    note_text: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[str] = mapped_column(String(30), nullable=False)

    finding: Mapped["Finding"] = relationship(back_populates="notes")


class InvestigationHistory(Base):
    __tablename__ = "investigation_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    finding_id: Mapped[str] = mapped_column(
        String(32), ForeignKey("findings.finding_id", ondelete="CASCADE"), nullable=False, index=True
    )
    previous_status: Mapped[str | None] = mapped_column(String(20), nullable=True)
    new_status: Mapped[str] = mapped_column(String(20), nullable=False)
    changed_by: Mapped[str] = mapped_column(String(80), nullable=False)
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    changed_at: Mapped[str] = mapped_column(String(30), nullable=False)

    finding: Mapped["Finding"] = relationship(back_populates="history")


class AnalysisRun(Base):
    __tablename__ = "analysis_runs"

    run_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    engine_version: Mapped[str] = mapped_column(String(20), nullable=False)
    triggered_by: Mapped[str] = mapped_column(String(80), nullable=False)
    total_transactions_scanned: Mapped[int] = mapped_column(Integer, nullable=False)
    compliance_findings_count: Mapped[int] = mapped_column(Integer, nullable=False)
    anomaly_findings_count: Mapped[int] = mapped_column(Integer, nullable=False)
    fairness_findings_count: Mapped[int] = mapped_column(Integer, nullable=False)
    started_at: Mapped[str] = mapped_column(String(30), nullable=False)
    completed_at: Mapped[str] = mapped_column(String(30), nullable=False)


class DataImportHistory(Base):
    __tablename__ = "data_import_history"

    import_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    file_name: Mapped[str] = mapped_column(String(120), nullable=False)
    source_path: Mapped[str] = mapped_column(String(255), nullable=False)
    records_in_file: Mapped[int] = mapped_column(Integer, nullable=False)
    records_inserted: Mapped[int] = mapped_column(Integer, nullable=False)
    records_skipped_existing: Mapped[int] = mapped_column(Integer, nullable=False)
    missing_values_count: Mapped[int] = mapped_column(Integer, nullable=False)
    duplicate_ids_count: Mapped[int] = mapped_column(Integer, nullable=False)
    integrity_errors_count: Mapped[int] = mapped_column(Integer, nullable=False)
    validation_status: Mapped[str] = mapped_column(String(30), nullable=False)
    validation_summary: Mapped[str] = mapped_column(Text, nullable=False)
    imported_by: Mapped[str] = mapped_column(String(80), nullable=False)
    imported_at: Mapped[str] = mapped_column(String(30), nullable=False)


class ManagerUser(Base):
    __tablename__ = "manager_users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(60), unique=True, nullable=False, index=True)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    role: Mapped[str] = mapped_column(String(40), nullable=False, default="Compliance Manager")
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[str] = mapped_column(String(30), nullable=False)
