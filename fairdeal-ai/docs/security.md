# FairDeal AI — Security & Privacy Architecture

## Implemented Controls

1. **Secrets Management:**
   - All secrets (`JWT_SECRET_KEY`, `INITIAL_MANAGER_PASSWORD`, `DATABASE_URL`, `CORS_ORIGINS`) are loaded from `backend/.env` via `python-dotenv`.
   - `backend/.env.example` contains placeholder values only; `.env` and `database/*.db` are excluded via `.gitignore`.
   - Frontend code contains zero secrets, passwords, or API keys.
   - No external AI/cloud API key is required.
2. **Password Storage & Authentication:**
   - Manager passwords are stored in SQLite (`manager_users.password_hash`) hashed with `bcrypt` (`rounds=12`).
   - `POST /api/v1/auth/login` verifies credentials and issues signed, expiring HS256 JWT tokens (`hmac.compare_digest` signature verification).
   - State-mutating and sensitive endpoints (`PATCH /findings/{id}/status`, `POST /findings/{id}/notes`, `POST /data/import`, `POST /analytics/run`, `GET /analytics/evaluation`) require a valid Bearer JWT (`401 Unauthorized` otherwise).
3. **API & File Security:**
   - CORS restricted to configured local frontend origin (`http://localhost:5173`).
   - Parameterized SQLAlchemy ORM queries prevent SQL injection.
   - Controlled CSV upload validates `.csv` extension, allowed target table names (`ALLOWED_IMPORT_FILES`), max upload size (`25 MB`), and resolves paths strictly inside `DATASET_DIR` to prevent path traversal.
   - Global FastAPI exception handler suppresses internal Python stack traces and database details from HTTP error responses.

## Local Prototype Limitations

- Read-only analytical views (`GET /dashboard/*`, `GET /findings/*`, `GET /analytics/fairness`, `GET /data-health`) are open for local demonstration convenience while all state-changing manager actions and ground-truth evaluation require JWT authentication; production deployment should place all endpoints behind corporate SSO/RBAC and HTTPS.
- Local SQLite single-writer locking should be migrated to PostgreSQL for multi-user concurrent production use.
