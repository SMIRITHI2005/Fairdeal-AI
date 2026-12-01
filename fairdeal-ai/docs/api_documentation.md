# FairDeal AI — REST API Documentation

Base URL: `/api/v1`

## Authentication

| Method | Endpoint | Auth | Purpose |
| :--- | :--- | :--- | :--- |
| `POST` | `/auth/login` | Public | Verify manager credentials against bcrypt hash; returns signed expiring HS256 JWT. |
| `GET` | `/auth/me` | Bearer JWT | Return currently authenticated manager profile. |

## Overview Dashboard

| Method | Endpoint | Auth | Purpose |
| :--- | :--- | :--- | :--- |
| `GET` | `/dashboard/summary` | Public | Transactions analysed, attention count, compliance severity mix, fairness signals, priority investigations, and recent review activity. |
| `GET` | `/dashboard/trends` | Public | 14-month series of vehicle volume, compliance findings, and ML anomaly findings. |

## Transactions

| Method | Endpoint | Auth | Purpose |
| :--- | :--- | :--- | :--- |
| `GET` | `/transactions` | Public | Paginated, filterable list of vehicle deals (`store_id`, `advisor_id`, `financing_type`, `vehicle_category`, `search`). |
| `GET` | `/transactions/{transaction_id}` | Public | Single vehicle transaction record. |
| `GET` | `/transactions/{transaction_id}/products` | Public | All F&I product evaluations linked to the transaction. |

## Investigation Intelligence & Workflow

| Method | Endpoint | Auth | Purpose |
| :--- | :--- | :--- | :--- |
| `GET` | `/findings` | Public | Paginated findings filterable by `category`, `severity`, `status`, `store_id`, `advisor_id`, and `search`. |
| `GET` | `/findings/{finding_id}` | Public | Full dossier: narrative (`what_happened`, `why_flagged`, `recommended_action`), supporting evidence, notes, history, and relevant source context. |
| `GET` | `/findings/{finding_id}/evidence` | Public | Supporting evidence rows for a finding. |
| `PATCH` | `/findings/{finding_id}/status` | Bearer JWT | Update status (`Open`, `Under Review`, `Resolved`, `Dismissed`), record reviewer/timestamp, and append audit history. |
| `POST` | `/findings/{finding_id}/notes` | Bearer JWT | Append a manager investigation note. |

## Analytics, Fairness Simulator & Evaluation

| Method | Endpoint | Auth | Purpose |
| :--- | :--- | :--- | :--- |
| `GET` | `/analytics/filters` | Public | Valid stores, advisors, product types, vehicle categories, and financing types. |
| `GET` | `/analytics/compliance` | Public | Compliance breakdown by rule, severity, store, and product. |
| `GET` | `/analytics/anomalies` | Public | ML anomaly breakdown by method, store, and top advisors. |
| `GET` | `/analytics/fairness` | Public | Interactive Fairness Lab metrics (`offer_rate`, `purchase_rate`, `pricing`), 95% Wilson CIs, small-sample notices, and plain-English interpretation. |
| `GET` | `/analytics/pricing` | Public | Comparable pricing quartiles and medians grouped by product, coverage level, and duration. |
| `POST` | `/analytics/fairness/simulate` | Public | Hypothetical What-If reference price simulation returning before-vs-after dispersion across groups. |
| `POST` | `/analytics/run` | Bearer JWT | Idempotently rerun all three engines while preserving existing manager review states and notes. |
| `GET` | `/analytics/evaluation` | Bearer JWT | Post-hoc Precision, Recall, and F1 benchmark against `test_ground_truth.csv`. |

## Data Health & System

| Method | Endpoint | Auth | Purpose |
| :--- | :--- | :--- | :--- |
| `GET` | `/data-health` | Public | Database record counts, missing/duplicate/integrity audit, and ground-truth isolation confirmation. |
| `POST` | `/data/import` | Bearer JWT | Controlled idempotent CSV ingestion from `DATASET_DIR` or validated `.csv` upload. |
| `GET` | `/data/import-history` | Public | Chronological CSV import history log. |
| `GET` | `/health` | Public | Backend and SQLite connectivity check. |
