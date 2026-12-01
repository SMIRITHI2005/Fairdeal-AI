"""Structured Investigation Intelligence narrative generator."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class InvestigationNarrative:
    title: str
    summary: str
    what_happened: str
    why_flagged: str
    comparable_group: str | None
    recommended_action: str


def build_compliance_narrative(
    rule_name: str,
    transaction_id: str,
    product_type: str,
    expected_condition: str,
    actual_condition: str,
    policy_id: str | None,
    recommended_action: str,
) -> InvestigationNarrative:
    """Create a clear manager-facing compliance investigation narrative."""
    policy_ref = f" under policy {policy_id}" if policy_id else ""
    title = f"{rule_name} — {product_type} ({transaction_id})"
    summary = f"{rule_name} detected on {transaction_id} ({product_type}): {actual_condition}"
    what_happened = (
        f"During evaluation of transaction {transaction_id} for {product_type}{policy_ref}, "
        f"the actual record showed: {actual_condition}."
    )
    why_flagged = (
        f"Configured rule '{rule_name}' requires: {expected_condition}. "
        f"Observed state: {actual_condition}."
    )
    return InvestigationNarrative(
        title=title,
        summary=summary,
        what_happened=what_happened,
        why_flagged=why_flagged,
        comparable_group=f"Governing policy {policy_id}" if policy_id else None,
        recommended_action=recommended_action,
    )


def build_anomaly_narrative(
    method_label: str,
    entity_label: str,
    metric_description: str,
    comparable_group: str,
    observed_value_str: str,
    baseline_value_str: str,
    deviation_str: str,
    recommended_action: str,
) -> InvestigationNarrative:
    """Create a statistical/ML anomaly narrative showing baseline, observed value, and deviation."""
    title = f"{method_label} — {entity_label}"
    summary = f"{metric_description}: observed {observed_value_str} vs baseline {baseline_value_str} ({deviation_str})."
    what_happened = (
        f"For {entity_label}, {metric_description} measured {observed_value_str}, "
        f"compared to {baseline_value_str} in the peer group ({comparable_group})."
    )
    why_flagged = (
        f"Detected via {method_label}. Deviation of {deviation_str} exceeded statistical threshold "
        f"relative to comparable transactions/peers."
    )
    return InvestigationNarrative(
        title=title,
        summary=summary,
        what_happened=what_happened,
        why_flagged=why_flagged,
        comparable_group=comparable_group,
        recommended_action=recommended_action,
    )


def build_fairness_narrative(
    metric_name: str,
    subject_label: str,
    group_a: str,
    group_b: str,
    n_a: int,
    n_b: int,
    observed_diff_str: str,
    stat_summary: str,
    controlled_factors: str,
    recommended_action: str,
) -> InvestigationNarrative:
    """Create a cautious, evidence-driven fairness investigation narrative."""
    title = f"{metric_name} Disparity — {subject_label}"
    summary = (
        f"{group_a} (n={n_a}) vs {group_b} (n={n_b}) shows {observed_diff_str} difference "
        f"after controlling for {controlled_factors}."
    )
    what_happened = (
        f"Comparing {group_a} (n={n_a}) and {group_b} (n={n_b}) on {metric_name} for {subject_label} "
        f"identified a {observed_diff_str} difference ({stat_summary})."
    )
    why_flagged = (
        f"Controlled comparison across {controlled_factors} exceeded minimum sample threshold "
        f"and statistical significance criteria ({stat_summary}). Note: statistical disparity signals "
        f"require human review and do not prove misconduct."
    )
    return InvestigationNarrative(
        title=title,
        summary=summary,
        what_happened=what_happened,
        why_flagged=why_flagged,
        comparable_group=f"Controlled for {controlled_factors} (n={n_a} vs n={n_b})",
        recommended_action=recommended_action,
    )
