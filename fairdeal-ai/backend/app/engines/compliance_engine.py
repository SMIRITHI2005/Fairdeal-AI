"""Rule-Based Compliance Engine for FairDeal AI.

Evaluates dealership transactions and F&I product records against active
synthetic dealership policies effective on each transaction date.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.engines.explanation_engine import build_compliance_narrative
from app.engines.risk_engine import assess_risk
from app.models.dealership import (
    ConsentDisclosure,
    DealershipPolicy,
    ExceptionApproval,
    Transaction,
    TransactionProduct,
)

ENGINE_SOURCE = "Rule-Based Compliance"


def _resolve_policy(
    policy_index: dict[tuple[str, str], list[DealershipPolicy]],
    store_id: str,
    product_type: str,
    txn_date: str,
) -> DealershipPolicy | None:
    for pol in policy_index.get((store_id, product_type), []):
        if pol.effective_from <= txn_date <= pol.effective_to:
            return pol
    return None


def _make_finding(
    *,
    fingerprint: str,
    rule_or_method: str,
    base_severity: str,
    txn: Transaction,
    tp: TransactionProduct,
    policy: DealershipPolicy | None,
    expected_condition: str,
    actual_condition: str,
    recommended_action: str,
    evidence_items: list[dict[str, Any]],
    magnitude_bonus: float = 0.0,
    insufficient_evidence: bool = False,
) -> dict[str, Any]:
    category = "Insufficient Evidence" if insufficient_evidence else "Compliance"
    risk = assess_risk(
        category=category,
        rule_or_method=rule_or_method,
        base_severity=base_severity,
        evidence_strength=1.0 if not insufficient_evidence else 0.5,
        magnitude_bonus=magnitude_bonus,
        insufficient_evidence=insufficient_evidence,
    )
    narrative = build_compliance_narrative(
        rule_name=rule_or_method,
        transaction_id=txn.transaction_id,
        product_type=tp.product_type,
        expected_condition=expected_condition,
        actual_condition=actual_condition,
        policy_id=policy.policy_id if policy else None,
        recommended_action=recommended_action,
    )
    return {
        "fingerprint": fingerprint,
        "engine_source": ENGINE_SOURCE,
        "category": "Compliance",
        "rule_or_method": rule_or_method,
        "severity": risk.severity,
        "risk_score": risk.risk_score,
        "risk_rationale": risk.risk_rationale,
        "finding_classification": risk.finding_classification,
        "title": narrative.title,
        "summary": narrative.summary,
        "what_happened": narrative.what_happened,
        "why_flagged": narrative.why_flagged,
        "comparable_group": narrative.comparable_group,
        "recommended_action": narrative.recommended_action,
        "transaction_id": txn.transaction_id,
        "transaction_product_id": tp.transaction_product_id,
        "store_id": txn.store_id,
        "advisor_id": txn.advisor_id,
        "product_type": tp.product_type,
        "event_date": txn.transaction_date,
        "evidence_items": evidence_items,
    }


def run_compliance_engine(db: Session) -> list[dict[str, Any]]:
    """Evaluate all imported transactions & products against configured policies."""
    txns = {t.transaction_id: t for t in db.scalars(select(Transaction)).all()}
    tps = db.scalars(select(TransactionProduct)).all()
    policies = db.scalars(select(DealershipPolicy)).all()
    consents = {
        c.transaction_product_id: c for c in db.scalars(select(ConsentDisclosure)).all()
    }
    exc_by_txp: dict[str, list[ExceptionApproval]] = defaultdict(list)
    for ex in db.scalars(select(ExceptionApproval)).all():
        exc_by_txp[ex.transaction_product_id].append(ex)

    policy_index: dict[tuple[str, str], list[DealershipPolicy]] = defaultdict(list)
    for pol in policies:
        policy_index[(pol.store_id, pol.product_type)].append(pol)

    # Track duplicate active product_id within the same transaction_id
    active_by_txn_prod: dict[tuple[str, str], list[TransactionProduct]] = defaultdict(list)
    for tp in tps:
        if tp.product_purchased and tp.cancellation_status == "Not Cancelled":
            active_by_txn_prod[(tp.transaction_id, tp.product_id)].append(tp)

    duplicate_txp_ids: set[str] = set()
    for _key, group in active_by_txn_prod.items():
        if len(group) > 1:
            sorted_group = sorted(group, key=lambda x: x.transaction_product_id)
            for dup in sorted_group[1:]:
                duplicate_txp_ids.add(dup.transaction_product_id)

    findings: list[dict[str, Any]] = []

    for tp in tps:
        txn = txns.get(tp.transaction_id)
        if txn is None:
            continue

        pol = _resolve_policy(policy_index, txn.store_id, tp.product_type, txn.transaction_date)
        if pol is None:
            findings.append(
                _make_finding(
                    fingerprint=f"compliance:missing_policy:{tp.transaction_product_id}",
                    rule_or_method="Insufficient Policy Coverage",
                    base_severity="Info",
                    txn=txn,
                    tp=tp,
                    policy=None,
                    expected_condition=f"Active policy for {txn.store_id} / {tp.product_type} on {txn.transaction_date}",
                    actual_condition="No effective policy version found in database",
                    recommended_action="Verify dealership policy effective date range before completing audit.",
                    evidence_items=[
                        {
                            "evidence_type": "Policy Lookup",
                            "label": "Policy Effective Date Coverage",
                            "expected_value": f"Effective policy on {txn.transaction_date}",
                            "actual_value": "Missing",
                            "metric_value": None,
                            "comparison_baseline": f"{txn.store_id} / {tp.product_type}",
                        }
                    ],
                    insufficient_evidence=True,
                )
            )
            continue

        consent = consents.get(tp.transaction_product_id)
        exceptions = exc_by_txp.get(tp.transaction_product_id, [])
        has_approved_exc = any(e.approval_status == "Approved" for e in exceptions)
        has_rejected_exc = any(e.approval_status == "Rejected" for e in exceptions)
        has_elig_override = any(
            e.approval_status == "Approved" and "Eligibility" in e.exception_type
            for e in exceptions
        )

        # Rule 1: Contradictory product status / purchased without offered
        flag_sum = int(tp.product_purchased) + int(tp.product_declined) + int(tp.product_not_offered)
        if (tp.product_purchased and not tp.product_offered) or flag_sum != 1:
            findings.append(
                _make_finding(
                    fingerprint=f"compliance:contradictory_status:{tp.transaction_product_id}",
                    rule_or_method="Contradictory Product Status",
                    base_severity="High",
                    txn=txn,
                    tp=tp,
                    policy=pol,
                    expected_condition="Mutually exclusive status flags and product_offered=True when purchased",
                    actual_condition=(
                        f"offered={tp.product_offered}, purchased={tp.product_purchased}, "
                        f"declined={tp.product_declined}, not_offered={tp.product_not_offered}"
                    ),
                    recommended_action="Reconcile product status flags in DMS export before finalizing deal audit.",
                    evidence_items=[
                        {
                            "evidence_type": "Status Flags",
                            "label": "Lifecycle Consistency",
                            "expected_value": "Exactly one outcome flag True; offered=True if purchased",
                            "actual_value": f"status={tp.product_status}, offered={tp.product_offered}",
                            "metric_value": str(flag_sum),
                            "comparison_baseline": "Mutually exclusive lifecycle state",
                        }
                    ],
                )
            )

        # Rule 2: Duplicate active product record on same transaction
        if tp.transaction_product_id in duplicate_txp_ids:
            findings.append(
                _make_finding(
                    fingerprint=f"compliance:duplicate_product:{tp.transaction_product_id}",
                    rule_or_method="Duplicate Product Record",
                    base_severity="High",
                    txn=txn,
                    tp=tp,
                    policy=pol,
                    expected_condition=f"Single active {tp.product_id} ({tp.product_type}) per transaction",
                    actual_condition=f"Duplicate purchased product {tp.product_id} recorded on {txn.transaction_id}",
                    recommended_action="Verify with F&I advisor whether duplicate contract was billed twice and initiate refund if duplicated.",
                    evidence_items=[
                        {
                            "evidence_type": "Duplicate Line Item",
                            "label": "Transaction Product Uniqueness",
                            "expected_value": "1 active record per (transaction_id, product_id)",
                            "actual_value": f"Duplicate {tp.transaction_product_id} on {txn.transaction_id}",
                            "metric_value": f"${tp.product_price or 0.0:.2f}",
                            "comparison_baseline": tp.product_id,
                        }
                    ],
                    magnitude_bonus=3.0,
                )
            )

        if not tp.product_purchased:
            continue

        # Rule 3: Purchased despite ineligibility
        if tp.eligibility_status == "Ineligible" and not has_elig_override:
            findings.append(
                _make_finding(
                    fingerprint=f"compliance:ineligible_sale:{tp.transaction_product_id}",
                    rule_or_method="Product Sold Despite Ineligibility",
                    base_severity="Critical",
                    txn=txn,
                    tp=tp,
                    policy=pol,
                    expected_condition=f"Eligibility rule: {pol.eligibility_rule}",
                    actual_condition=f"Sold while eligibility_status='Ineligible' ({tp.eligibility_reason})",
                    recommended_action="Review eligibility criteria and cancel/refund policy if customer vehicle/financing does not qualify.",
                    evidence_items=[
                        {
                            "evidence_type": "Eligibility Check",
                            "label": "Policy Eligibility Rule",
                            "expected_value": pol.eligibility_rule,
                            "actual_value": f"{tp.eligibility_status}: {tp.eligibility_reason}",
                            "metric_value": f"{txn.vehicle_condition} {txn.vehicle_year} / {txn.financing_type}",
                            "comparison_baseline": pol.policy_id,
                        }
                    ],
                    magnitude_bonus=5.0,
                )
            )

        # Rule 4: Consent & Disclosure checks (strictly respect policy boolean flags!)
        if pol.consent_required:
            if consent is None:
                findings.append(
                    _make_finding(
                        fingerprint=f"compliance:missing_consent_record:{tp.transaction_product_id}",
                        rule_or_method="Missing Consent Record",
                        base_severity="Info",
                        txn=txn,
                        tp=tp,
                        policy=pol,
                        expected_condition="Consent & disclosure record present when consent_required=True",
                        actual_condition="No matching record in consent_disclosures table",
                        recommended_action="Locate archived customer consent packet or verify data ingestion completeness.",
                        evidence_items=[
                            {
                                "evidence_type": "Documentation",
                                "label": "Consent Record Presence",
                                "expected_value": "Consent record required",
                                "actual_value": "Unavailable",
                                "metric_value": None,
                                "comparison_baseline": pol.policy_id,
                            }
                        ],
                        insufficient_evidence=True,
                    )
                )
            elif consent.consent_status == "Missing":
                findings.append(
                    _make_finding(
                        fingerprint=f"compliance:missing_consent:{tp.transaction_product_id}",
                        rule_or_method="Missing Customer Consent",
                        base_severity="Critical",
                        txn=txn,
                        tp=tp,
                        policy=pol,
                        expected_condition=f"consent_required=True under {pol.policy_id}; recorded consent_status='Obtained'",
                        actual_condition=f"consent_status='{consent.consent_status}', signature='{consent.digital_signature_status}'",
                        recommended_action="Obtain and verify signed customer consent record before closing the audit.",
                        evidence_items=[
                            {
                                "evidence_type": "Consent Audit",
                                "label": "Customer Consent Status",
                                "expected_value": "Obtained (with timestamp & signature)",
                                "actual_value": f"{consent.consent_status} (timestamp={consent.consent_timestamp})",
                                "metric_value": consent.documentation_status,
                                "comparison_baseline": pol.policy_id,
                            }
                        ],
                        magnitude_bonus=6.0,
                    )
                )

        if pol.disclosure_required and consent is not None and consent.disclosure_status == "Missing":
            findings.append(
                _make_finding(
                    fingerprint=f"compliance:missing_disclosure:{tp.transaction_product_id}",
                    rule_or_method="Missing Required Disclosure",
                    base_severity="High",
                    txn=txn,
                    tp=tp,
                    policy=pol,
                    expected_condition=f"disclosure_required=True under {pol.policy_id} ({pol.policy_version})",
                    actual_condition=f"disclosure_status='{consent.disclosure_status}', method='{consent.disclosure_method}'",
                    recommended_action="Review original F&I disclosure packet delivery and confirm customer acknowledgment.",
                    evidence_items=[
                        {
                            "evidence_type": "Disclosure Audit",
                            "label": "Required Disclosure Status",
                            "expected_value": "Provided",
                            "actual_value": f"{consent.disclosure_status} (timestamp={consent.disclosure_timestamp})",
                            "metric_value": pol.policy_version,
                            "comparison_baseline": pol.policy_id,
                        }
                    ],
                    magnitude_bonus=4.0,
                )
            )

        # Rule 5: Incomplete documentation / invalid signature
        if consent is not None and (
            consent.documentation_status == "Incomplete"
            or consent.digital_signature_status == "Invalid"
            or (consent.document_reference is None and consent.consent_status != "Missing")
        ):
            # Avoid double-flagging if already flagged for invalid cancellation or missing disclosure
            is_invalid_cancel = tp.cancellation_status == "Invalid Cancellation"
            is_missing_disc = pol.disclosure_required and consent.disclosure_status == "Missing"
            if not is_invalid_cancel and not is_missing_disc:
                actual_value_msg = (
                    f"documentation_status='{consent.documentation_status}', "
                    f"signature='{consent.digital_signature_status}', doc_ref={consent.document_reference}"
                )
                findings.append(
                    _make_finding(
                        fingerprint=f"compliance:incomplete_docs:{tp.transaction_product_id}",
                        rule_or_method="Incomplete Documentation / Invalid Signature",
                        base_severity="High",
                        txn=txn,
                        tp=tp,
                        policy=pol,
                        expected_condition="Complete document_reference and Verified/valid signature",
                        actual_condition=actual_value_msg,
                        recommended_action="Audit digital contract envelope and archive missing document reference.",
                        evidence_items=[
                            {
                                "evidence_type": "Document Integrity",
                                "label": "Contract & Signature Verification",
                                "expected_value": "Complete / Verified",
                                "actual_value": actual_value_msg,
                                "metric_value": consent.consent_record_id,
                                "comparison_baseline": pol.policy_id,
                            }
                        ],
                    )
                )

        # Rule 6: Inconsistent timestamps (consent signed before required disclosure provided)
        if (
            consent is not None
            and consent.consent_timestamp
            and consent.disclosure_timestamp
        ):
            try:
                c_dt = datetime.fromisoformat(consent.consent_timestamp)
                d_dt = datetime.fromisoformat(consent.disclosure_timestamp)
                if c_dt < d_dt:
                    mins_before = round((d_dt - c_dt).total_seconds() / 60.0, 1)
                    findings.append(
                        _make_finding(
                            fingerprint=f"compliance:inconsistent_timestamps:{tp.transaction_product_id}",
                            rule_or_method="Inconsistent Consent & Disclosure Timestamps",
                            base_severity="Medium",
                            txn=txn,
                            tp=tp,
                            policy=pol,
                            expected_condition="disclosure_timestamp <= consent_timestamp",
                            actual_condition=f"Consent timestamp ({consent.consent_timestamp}) precedes disclosure ({consent.disclosure_timestamp}) by {mins_before} min",
                            recommended_action="Verify e-signature workflow sequence to confirm disclosures were presented prior to acceptance.",
                            evidence_items=[
                                {
                                    "evidence_type": "Timestamp Sequence",
                                    "label": "Consent vs Disclosure Chronology",
                                    "expected_value": f"Disclosure before consent (>= {consent.disclosure_timestamp})",
                                    "actual_value": f"Consent={consent.consent_timestamp}, Disclosure={consent.disclosure_timestamp}",
                                    "metric_value": f"-{mins_before} min",
                                    "comparison_baseline": consent.consent_record_id,
                                }
                            ],
                            magnitude_bonus=3.0,
                        )
                    )
            except ValueError:
                pass

        # Rule 7: Exception approval rejected yet transaction proceeded
        if has_rejected_exc:
            rej = next(e for e in exceptions if e.approval_status == "Rejected")
            findings.append(
                _make_finding(
                    fingerprint=f"compliance:rejected_exception_proceeded:{tp.transaction_product_id}",
                    rule_or_method="Rejected Exception Proceeded",
                    base_severity="Critical",
                    txn=txn,
                    tp=tp,
                    policy=pol,
                    expected_condition="Product cannot close at requested exception price after manager rejection",
                    actual_condition=f"Exception {rej.exception_id} was Rejected ({rej.rejection_reason}) yet product remained Purchased at ${tp.product_price or 0.0:.2f}",
                    recommended_action="Escalate to F&I Director to review unauthorized override and issue customer price adjustment if required.",
                    evidence_items=[
                        {
                            "evidence_type": "Exception Decision",
                            "label": "Manager Approval Override",
                            "expected_value": "Approved or transaction repriced/cancelled",
                            "actual_value": f"Status=Rejected ({rej.rejection_reason})",
                            "metric_value": f"${tp.product_price or 0.0:.2f}",
                            "comparison_baseline": f"Requested ${rej.requested_price:.2f}",
                        }
                    ],
                    magnitude_bonus=7.0,
                )
            )

        # Rule 8: Pricing limit checks (exceeds max / below min / missing threshold approval / approved mismatch)
        if tp.product_price is not None:
            price = float(tp.product_price)
            if price > pol.maximum_price and not has_rejected_exc:
                pct_over = ((price - pol.maximum_price) / pol.maximum_price) * 100.0
                findings.append(
                    _make_finding(
                        fingerprint=f"compliance:price_exceeds_max:{tp.transaction_product_id}",
                        rule_or_method="Price Exceeds Policy Maximum",
                        base_severity="High",
                        txn=txn,
                        tp=tp,
                        policy=pol,
                        expected_condition=f"product_price <= ${pol.maximum_price:.2f} under {pol.policy_id}",
                        actual_condition=f"Charged ${price:.2f} (+{pct_over:.1f}% above policy cap ${pol.maximum_price:.2f})",
                        recommended_action="Review contract pricing worksheet and refund any unauthorized overcharge above policy cap.",
                        evidence_items=[
                            {
                                "evidence_type": "Policy Price Cap",
                                "label": "Maximum Policy Price",
                                "expected_value": f"<= ${pol.maximum_price:.2f}",
                                "actual_value": f"${price:.2f}",
                                "metric_value": f"+{pct_over:.1f}%",
                                "comparison_baseline": pol.approved_price_range,
                            }
                        ],
                        magnitude_bonus=min(9.0, pct_over / 4.0),
                    )
                )
            elif price < pol.minimum_price and not has_approved_exc:
                pct_under = ((pol.minimum_price - price) / pol.minimum_price) * 100.0
                findings.append(
                    _make_finding(
                        fingerprint=f"compliance:price_below_min:{tp.transaction_product_id}",
                        rule_or_method="Price Below Policy Minimum",
                        base_severity="Medium",
                        txn=txn,
                        tp=tp,
                        policy=pol,
                        expected_condition=f"product_price >= ${pol.minimum_price:.2f} or Approved discount exception",
                        actual_condition=f"Sold at ${price:.2f} (-{pct_under:.1f}% below policy minimum ${pol.minimum_price:.2f}) with no approval",
                        recommended_action="Confirm whether an undocumented promotional or fleet discount was authorized by management.",
                        evidence_items=[
                            {
                                "evidence_type": "Policy Price Floor",
                                "label": "Minimum Policy Price",
                                "expected_value": f">= ${pol.minimum_price:.2f}",
                                "actual_value": f"${price:.2f}",
                                "metric_value": f"-{pct_under:.1f}%",
                                "comparison_baseline": pol.approved_price_range,
                            }
                        ],
                        magnitude_bonus=min(6.0, pct_under / 5.0),
                    )
                )
            elif (
                pol.approval_required
                and pol.approval_threshold < price <= pol.maximum_price
                and not has_approved_exc
                and not has_rejected_exc
            ):
                exc_state = exceptions[0].approval_status if exceptions else "No Exception Record"
                findings.append(
                    _make_finding(
                        fingerprint=f"compliance:missing_exception_approval:{tp.transaction_product_id}",
                        rule_or_method="Missing Required Exception Approval",
                        base_severity="High",
                        txn=txn,
                        tp=tp,
                        policy=pol,
                        expected_condition=f"Manager approval required when price > ${pol.approval_threshold:.2f}",
                        actual_condition=f"Price ${price:.2f} exceeded threshold ${pol.approval_threshold:.2f} (approval state: {exc_state})",
                        recommended_action="Obtain retroactive F&I Director review or verify exception workflow log.",
                        evidence_items=[
                            {
                                "evidence_type": "Approval Threshold",
                                "label": "Exception Approval Verification",
                                "expected_value": f"Approved exception for price > ${pol.approval_threshold:.2f}",
                                "actual_value": f"${price:.2f} ({exc_state})",
                                "metric_value": f"+${price - pol.approval_threshold:.2f}",
                                "comparison_baseline": pol.policy_id,
                            }
                        ],
                        magnitude_bonus=4.0,
                    )
                )

            # Price differs from approved_price or missing approved_price
            if tp.approved_price is not None and abs(price - float(tp.approved_price)) > 0.01:
                diff = price - float(tp.approved_price)
                findings.append(
                    _make_finding(
                        fingerprint=f"compliance:price_vs_approved_mismatch:{tp.transaction_product_id}",
                        rule_or_method="Price Differs From Approved Price",
                        base_severity="High",
                        txn=txn,
                        tp=tp,
                        policy=pol,
                        expected_condition=f"Billed product_price must match approved_price (${float(tp.approved_price):.2f})",
                        actual_condition=f"Billed ${price:.2f} vs approved ${float(tp.approved_price):.2f} (difference ${diff:+.2f})",
                        recommended_action="Compare final retail contract against manager approval log and reconcile discrepancy.",
                        evidence_items=[
                            {
                                "evidence_type": "Price Reconciliation",
                                "label": "Billed vs Approved Price",
                                "expected_value": f"${float(tp.approved_price):.2f}",
                                "actual_value": f"${price:.2f}",
                                "metric_value": f"${diff:+.2f}",
                                "comparison_baseline": "Manager Approved Price",
                            }
                        ],
                        magnitude_bonus=min(8.0, abs(diff) / 60.0),
                    )
                )
            elif (
                tp.approved_price is None
                and not has_rejected_exc
                and not (pol.approval_required and price > pol.approval_threshold and not has_approved_exc)
                and price <= pol.maximum_price
            ):
                findings.append(
                    _make_finding(
                        fingerprint=f"compliance:missing_approved_price:{tp.transaction_product_id}",
                        rule_or_method="Missing Approved Price Reference",
                        base_severity="Medium",
                        txn=txn,
                        tp=tp,
                        policy=pol,
                        expected_condition="Purchased product requires recorded approved_price reference",
                        actual_condition=f"approved_price is null on purchased product billed at ${price:.2f}",
                        recommended_action="Confirm manager sign-off on worksheet and populate approved_price audit field.",
                        evidence_items=[
                            {
                                "evidence_type": "Pricing Audit Field",
                                "label": "Approved Price Reference",
                                "expected_value": "Non-null approved_price",
                                "actual_value": "Missing (null)",
                                "metric_value": f"${price:.2f}",
                                "comparison_baseline": pol.approved_price_range,
                            }
                        ],
                    )
                )

        # Rule 9: Invalid product cancellation documentation
        if tp.cancellation_status == "Invalid Cancellation" or (
            tp.product_status == "Cancelled"
            and tp.cancellation_date is not None
            and tp.refund_amount <= 0.0
        ):
            findings.append(
                _make_finding(
                    fingerprint=f"compliance:invalid_cancellation:{tp.transaction_product_id}",
                    rule_or_method="Invalid Cancellation Documentation",
                    base_severity="High",
                    txn=txn,
                    tp=tp,
                    policy=pol,
                    expected_condition=f"Valid cancellation refund per {pol.policy_id}: {pol.cancellation_rule}",
                    actual_condition=(
                        f"cancellation_status='{tp.cancellation_status}', cancellation_date={tp.cancellation_date}, "
                        f"refund_amount=${tp.refund_amount:.2f}"
                    ),
                    recommended_action="Verify customer cancellation request, calculate owed refund, and complete cancellation documentation.",
                    evidence_items=[
                        {
                            "evidence_type": "Cancellation Audit",
                            "label": "Refund & Cancellation Completeness",
                            "expected_value": "Valid refund > $0.00 and Complete documentation",
                            "actual_value": f"status={tp.cancellation_status}, refund=${tp.refund_amount:.2f}",
                            "metric_value": f"${tp.refund_amount:.2f}",
                            "comparison_baseline": f"Billed ${tp.product_price or 0.0:.2f}",
                        }
                    ],
                    magnitude_bonus=4.0,
                )
            )

    return findings
