# FairDeal AI — Analytical Methods

## 1. Rule-Based Compliance Engine (`compliance_engine.py`)

Each `transaction_products` record is joined with its parent `transactions` row and resolved against the single `dealership_policies` version matching `(store_id, product_type)` with `effective_from <= transaction_date <= effective_to`.

- Strictly respects policy applicability flags (`consent_required`, `disclosure_required`, `approval_required`) — e.g., missing disclosure on `v1.0 Maintenance Plan` (`disclosure_required=False`) is **not** flagged.
- Separates missing reference data into `Insufficient Evidence` rather than fabricating violations.
- Detects: missing consent, missing required disclosure, incomplete documentation / invalid signature, consent timestamp preceding disclosure timestamp, ineligible product sales, prices above maximum / below minimum without approval, missing threshold approvals, rejected exceptions that proceeded, billed vs. approved price mismatches, missing approved-price references, invalid cancellations, contradictory status flags, and duplicate active products.

## 2. ML-Based Anomaly Detection Engine (`anomaly_engine.py`)

Combines three complementary methods without leaking `test_ground_truth.csv`:

1. **Comparable-Group IQR Fences:** Groups offered products by `(product_type, coverage_level, coverage_term_months, policy_version)` (falling back to `(product_type, coverage_level)` when `n < 20`) so higher-tier plans (`Premium`, `72m`) are compared strictly against peers of the same tier and duration.
2. **Robust MAD / Standard Z-Scores:** Evaluates transaction price deviations and advisor-level rates (`gap_offer_rate`, `purchase_rate_offered`, `exception_rate`, `median_price_dev_pct`) across the 25-advisor cohort.
3. **Scikit-learn `IsolationForest`:** Trained on standardized comparable-normalized features (`pct_dev_median`, `z_score`, `price_to_vehicle_ratio`, `margin_ratio`, `coverage_term_months`).
4. **Temporal Shift Detection:** Compares baseline vs. post-shift windows per advisor and per store-product pair to surface sudden jumps in pricing or behavior.

## 3. Fairness Analytics Engine & Simulator (`fairness_engine.py`)

- **Approved Dimensions Only:** Uses non-sensitive business groupings (`store_id`, `advisor_id`, `product_type`, `coverage_level`, `coverage_term_months`, `vehicle_category`, `financing_type`, `eligibility_status`, `policy_version`, `customer_segment`).
- **Metrics & Safeguards:**
  - `Offer Rate = Offered / Eligible × 100` (95% Wilson CI; declined offers count as offered).
  - `Purchase Rate = Purchased / Offered × 100` (explicitly caveats customer agency).
  - `Price Residual = ((Transaction Price - Comparable Group Median) / Comparable Group Median) × 100`.
  - Statistical testing via `scipy.stats` (`chi2_contingency` / `fisher_exact` for rates; `mannwhitneyu` for price residuals).
  - Minimum sample threshold `n >= 15`: small cohorts (such as `STORE005 + EV/Hybrid + Lease`) are withheld rather than flagged.
- **Fairness What-If Simulator:** Applies a user-selected hypothetical reference price across a comparable cohort and reports before-vs-after median spread, explicitly labeled as a non-predictive hypothetical exercise.

## 4. Transparent Risk Scoring (`risk_engine.py`)

Deterministic formula: `min(99.0, severity_base × evidence_strength + magnitude_bonus)`, paired with a human-readable `risk_rationale` explaining every score.
