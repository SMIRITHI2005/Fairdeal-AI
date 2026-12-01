"""Transparent, configurable risk classification and scoring engine."""

from __future__ import annotations

from dataclasses import dataclass

# Configurable severity -> base score mapping (no opaque AI-generated scores)
SEVERITY_BASE_SCORES: dict[str, float] = {
    "Critical": 90.0,
    "High": 75.0,
    "Medium": 52.0,
    "Low": 28.0,
    "Info": 12.0,
}

CLASSIFICATION_LABELS: dict[str, str] = {
    "Compliance": "Confirmed Policy / Documentation Failure",
    "Anomaly": "Statistical / ML Behavioral Anomaly",
    "Fairness": "Potential Fairness Disparity (Review Required)",
    "Insufficient Evidence": "Insufficient Data / Evidence",
}


@dataclass(frozen=True)
class RiskAssessment:
    severity: str
    risk_score: float
    risk_rationale: str
    finding_classification: str


def assess_risk(
    category: str,
    rule_or_method: str,
    base_severity: str,
    evidence_strength: float = 1.0,
    magnitude_bonus: float = 0.0,
    insufficient_evidence: bool = False,
) -> RiskAssessment:
    """
    Compute a deterministic, explainable risk score (0-100) and classification.

    evidence_strength: 0.0 to 1.0 multiplier reflecting completeness of evidence.
    magnitude_bonus: 0.0 to 9.0 adjustment for severity magnitude (e.g., % over cap or p-value strength).
    """
    if insufficient_evidence:
        return RiskAssessment(
            severity="Info",
            risk_score=15.0,
            risk_rationale=(
                f"Classified as {CLASSIFICATION_LABELS['Insufficient Evidence']} "
                f"because required reference data for '{rule_or_method}' was unavailable."
            ),
            finding_classification=CLASSIFICATION_LABELS["Insufficient Evidence"],
        )

    sev = base_severity if base_severity in SEVERITY_BASE_SCORES else "Medium"
    base = SEVERITY_BASE_SCORES[sev]
    clamped_strength = max(0.5, min(1.0, evidence_strength))
    clamped_bonus = max(0.0, min(9.0, magnitude_bonus))
    score = round(min(99.0, base * clamped_strength + clamped_bonus), 1)

    classification = CLASSIFICATION_LABELS.get(category, "Audit Finding")
    rationale = (
        f"Severity '{sev}' (base {base:.0f} × evidence strength {clamped_strength:.2f} "
        f"+ magnitude adjustment {clamped_bonus:.1f} = {score:.1f}/100) under '{classification}'."
    )
    return RiskAssessment(
        severity=sev,
        risk_score=score,
        risk_rationale=rationale,
        finding_classification=classification,
    )
