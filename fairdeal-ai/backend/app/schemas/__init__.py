"""Pydantic schemas for request/response validation."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    username: str = Field(..., min_length=1, max_length=60)
    password: str = Field(..., min_length=1, max_length=128)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_at: int
    username: str
    full_name: str
    role: str


class UserInfo(BaseModel):
    username: str
    full_name: str
    role: str


class FindingStatusUpdate(BaseModel):
    status: str = Field(..., pattern="^(Open|Under Review|Resolved|Dismissed)$")
    comment: str | None = Field(default=None, max_length=1000)


class FindingNoteCreate(BaseModel):
    note_text: str = Field(..., min_length=1, max_length=2000)


class FairnessSimulationRequest(BaseModel):
    product_type: str = Field(..., min_length=2, max_length=60)
    reference_price: float = Field(..., gt=0.0, le=50000.0)
    store_id: str | None = Field(default=None, max_length=20)
    coverage_level: str | None = Field(default=None, max_length=30)
    coverage_term_months: int | None = Field(default=None, ge=6, le=120)
    vehicle_category: str | None = Field(default=None, max_length=30)
    financing_type: str | None = Field(default=None, max_length=20)
    group_by: str = Field(default="advisor_id", pattern="^(advisor_id|store_id|customer_segment)$")


class EvidenceOut(BaseModel):
    id: int
    evidence_type: str
    label: str
    expected_value: str | None
    actual_value: str | None
    metric_value: str | None
    comparison_baseline: str | None

    model_config = {"from_attributes": True}


class NoteOut(BaseModel):
    id: int
    author: str
    note_text: str
    created_at: str

    model_config = {"from_attributes": True}


class HistoryOut(BaseModel):
    id: int
    previous_status: str | None
    new_status: str
    changed_by: str
    comment: str | None
    changed_at: str

    model_config = {"from_attributes": True}


class FindingSummaryOut(BaseModel):
    finding_id: str
    engine_source: str
    category: str
    rule_or_method: str
    severity: str
    risk_score: float
    finding_classification: str
    title: str
    summary: str
    transaction_id: str | None
    transaction_product_id: str | None
    store_id: str | None
    advisor_id: str | None
    product_type: str | None
    event_date: str | None
    status: str
    detected_at: str
    updated_at: str

    model_config = {"from_attributes": True}


class FindingDetailOut(FindingSummaryOut):
    risk_rationale: str
    what_happened: str
    why_flagged: str
    comparable_group: str | None
    recommended_action: str
    reviewed_by: str | None
    reviewed_at: str | None
    evidence_items: list[EvidenceOut] = []
    notes: list[NoteOut] = []
    history: list[HistoryOut] = []


class FindingDetailResponse(BaseModel):
    finding: FindingDetailOut
    context: dict[str, Any]
