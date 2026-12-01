# FairDeal AI — Intelligent F&I Compliance & Fairness Auditor

FairDeal AI is a locally runnable automotive Finance & Insurance (F&I) auditing platform combining a FastAPI + SQLAlchemy + SQLite backend, three independent analytical intelligence engines, and a React + TypeScript + Tailwind CSS investigation workspace.

> **Disclaimer:** All dealership stores, advisors, customers, transactions, and policies in `dataset/` are strictly synthetic demonstration data. Findings identify potential risks for human review and never automatically accuse advisors or dealerships of misconduct.

---

## Project Structure

```text
fairdeal-ai/
├── backend/
│   ├── app/
│   │   ├── api/v1/         # FastAPI REST endpoints
│   │   ├── core/           # Env config, SQLAlchemy DB, bcrypt & JWT security
│   │   ├── engines/        # Compliance, Anomaly, Fairness, Risk, Explanation engines
│   │   ├── models/         # SQLite/PostgreSQL-ready ORM models
│   │   ├── schemas/        # Pydantic request/response schemas
│   │   ├── services/       # Import, analysis orchestration, investigation, evaluation
│   │   ├── tests/          # Pytest unit & integration tests
│   │   └── main.py         # FastAPI app & startup bootstrap
│   ├── .env.example        # Environment template (copy to .env)
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/     # Badges, Manager Auth Modal
│   │   ├── hooks/          # Auth context
│   │   ├── layouts/        # Compact aubergine sidebar shell
│   │   ├── pages/          # Overview, Investigations, Detail, Fairness Lab, Data Health
│   │   ├── services/       # Axios API client
│   │   └── types/          # TypeScript interfaces
│   └── package.json
├── dataset/                # Synthetic CSV dataset (5,000 transactions, 14,120 products)
├── database/               # Local SQLite database (fairdeal.db)
└── docs/                   # Architecture, API, Analytical Methods, Security docs
```

---

## Prerequisites

- Python 3.11+
- Node.js 20+ and npm

---

## Setup & Local Execution

### 1. Configure Backend Environment

```powershell
cd fairdeal-ai\backend
copy .env.example .env
```

Edit `backend/.env` and set a strong `JWT_SECRET_KEY` and `INITIAL_MANAGER_PASSWORD`.

### 2. Install & Run Backend

```powershell
cd fairdeal-ai\backend
pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

On initial startup, the backend automatically:
1. Creates SQLite tables in `database/fairdeal.db`.
2. Seeds the configured local manager account (hashed with `bcrypt`).
3. Idempotently imports the CSV files from `dataset/` (excluding `test_ground_truth.csv` from operational tables).
4. Runs the Compliance, ML Anomaly, and Fairness engines.

Interactive API docs are available at `http://127.0.0.1:8000/docs`.

### 3. Install & Run Frontend

```powershell
cd fairdeal-ai\frontend
npm install
npm run dev
```

Open `http://localhost:5173` in your browser. Use **Manager Sign In** in the sidebar with the username and password configured in `backend/.env` to update investigation statuses, add audit notes, or trigger controlled CSV imports.

---

## Testing & Verification

### Backend Tests

```powershell
cd fairdeal-ai\backend
pytest app/tests/test_import.py app/tests/test_engines.py -v
```

### Frontend Build & Tests

```powershell
cd fairdeal-ai\frontend
npm run build
npm test
```

---

## Documentation

- [System Architecture](docs/architecture.md)
- [REST API Documentation](docs/api_documentation.md)
- [Analytical Methods](docs/analytical_methods.md)
- [Security & Secret Management](docs/security.md)
