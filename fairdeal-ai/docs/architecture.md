# FairDeal AI — System Architecture

## 1. High-Level Data Flow

```text
DATASET (CSV files in fairdeal-ai/dataset/)
   │   (test_ground_truth.csv strictly excluded from engine inputs)
   ▼
IDEMPOTENT DATA IMPORT & VALIDATION (import_service.py)
   ▼
SQLITE DATABASE (fairdeal-ai/database/fairdeal.db via SQLAlchemy ORM)
   │
   ├──► Rule-Based Compliance Engine (compliance_engine.py)
   ├──► ML-Based Anomaly Detection Engine (anomaly_engine.py)
   └──► Fairness Analytics Engine & Simulator (fairness_engine.py)
          │
          ▼
   RISK SCORING & EXPLAINABILITY (risk_engine.py + explanation_engine.py)
          │
          ▼
   FASTAPI REST API (/api/v1/*) + JWT AUTHENTICATION (bcrypt + HS256)
          │
          ▼
   REACT + TYPESCRIPT + TAILWIND UI (Overview, Investigations, Fairness Lab, Data Health)
```

## 2. Backend Module Separation (`fairdeal-ai/backend/app/`)

- `core/`: Environment-based `Settings`, SQLAlchemy engine/session setup (`SQLite` with WAL & FK enforcement, structured for PostgreSQL migration via `DATABASE_URL`), `bcrypt` password hashing, and HS256 JWT verification.
- `models/`: Normalized relational ORM models separating source dealership records (`dealership.py`) from analytical findings, evidence, manager notes, audit history, import logs, and manager accounts (`audit.py`).
- `schemas/`: Strict Pydantic v2 request/response validation schemas.
- `engines/`: Independent analytical modules (`compliance_engine.py`, `anomaly_engine.py`, `fairness_engine.py`, `risk_engine.py`, `explanation_engine.py`).
- `services/`: Business orchestration (`import_service.py`, `analysis_service.py`, `finding_service.py`, `dashboard_service.py`, `data_health_service.py`, `evaluation_service.py`).
- `api/v1/`: Versioned REST route handlers with clean HTTP error handling and no raw exception leakage.

## 3. PostgreSQL Readiness

`backend/app/core/database.py` isolates SQLite-specific `PRAGMA` listeners behind `url.startswith("sqlite")`. Switching to PostgreSQL only requires updating `DATABASE_URL` in `backend/.env` and installing a PostgreSQL driver (e.g., `psycopg`).
