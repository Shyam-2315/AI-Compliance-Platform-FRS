# AI Compliance Platform Backend

FastAPI backend for the Hopkins Consulting & Co. beta delivery of the AI-Powered Quality Assurance and Compliance Platform.

## Backend Responsibilities

- authentication and MFA
- public invitation-based onboarding endpoints
- RBAC and organization scoping
- organization, team, role, and permission management
- provider, patient, and claim workflows
- document upload, OCR, and rule validation
- AI findings generation
- reports, notifications, and audit logs
- CSV/PDF exports

## Stack

- FastAPI
- SQLAlchemy 2.x
- Alembic
- PostgreSQL
- Pydantic v2
- passlib bcrypt hashing
- pytest
- ruff

## Local Setup

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
```

Start PostgreSQL:

```bash
docker start ai_compliance_postgres
```

If the container does not exist:

```bash
docker run --name ai_compliance_postgres \
  -e POSTGRES_USER=postgres \
  -e POSTGRES_PASSWORD=postgres \
  -e POSTGRES_DB=ai_compliance \
  -p 5432:5432 \
  -d postgres:16
```

Run migrations and start the API:

```bash
alembic upgrade head
uvicorn app.main:app --host 0.0.0.0 --port 8001 --reload
```

API base:

```text
http://localhost:8001/api
```

OpenAPI docs:

```text
http://localhost:8001/docs
```

## Required Local Environment Values

Typical local values:

```bash
DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/ai_compliance
JWT_SECRET_KEY=replace-with-a-long-random-secret
DEBUG=true
ENVIRONMENT=local
MFA_ENABLED=false
CORS_ALLOWED_ORIGINS=http://localhost:8080,http://127.0.0.1:8080,http://localhost:5173,http://127.0.0.1:5173
```

The frontend should use:

```bash
VITE_API_BASE_URL=http://localhost:8001/api
```

## Local Demo Credentials

- Organization: `Acme Behavioral Health`
- Email: `admin@example.com`
- Password: `Admin123!`

## Authentication Notes

- `MFA_ENABLED=false` returns an access token directly from `POST /api/auth/login`
- `MFA_ENABLED=true` returns `requires_mfa=true`, `mfa_token`, and a local-only `debug_otp`
- `DEBUG=false` and `ENVIRONMENT=production` suppress debug MFA and reset secrets

## Upload and OCR Notes

Supported upload types:

- `.txt`
- `.pdf`
- `.docx`
- `.png`
- `.jpg`
- `.jpeg`
- `.tif`
- `.tiff`
- `.bmp`

Unsupported file types return `415 Unsupported Media Type`.

## Core Endpoint Groups

Authentication:

- `POST /api/auth/login`
- `POST /api/auth/mfa/verify`
- `POST /api/auth/mfa/resend`
- `POST /api/auth/forgot-password`
- `POST /api/auth/reset-password`
- `POST /api/auth/change-password`
- `POST /api/auth/first-time-password`
- `GET /api/auth/me`

Public onboarding:

- `POST /api/public/organizations/register`

Administration:

- `GET|POST /api/admin/organizations`
- `GET|PATCH|DELETE /api/admin/organizations/{organization_id}`
- `POST /api/admin/organizations/{organization_id}/resend-invite`
- `GET|POST /api/team/users`
- `GET|PATCH|DELETE /api/team/users/{user_id}`
- `GET|POST /api/roles`
- `GET /api/permissions`

Core operations:

- `GET /api/dashboard/summary`
- `GET|POST /api/providers`
- `GET|PATCH|DELETE /api/providers/{provider_id}`
- `GET|POST /api/patients`
- `GET|PATCH|DELETE /api/patients/{patient_id}`
- `GET|POST /api/claims`
- `GET /api/claims/{claim_id}`
- `POST /api/claims/{claim_id}/documents`
- `POST /api/claims/{claim_id}/validate`
- `GET /api/claims/{claim_id}/ai-findings`
- `POST /api/claims/{claim_id}/review`
- `GET /api/claims/{claim_id}/report.pdf`

Masters:

- `GET|POST /api/masters/bhs-matrix`
- `GET|PATCH|DELETE /api/masters/bhs-matrix/{record_id}`
- `POST /api/masters/bhs-matrix/import`
- `GET /api/masters/bhs-matrix/export`
- `GET /api/masters/bhs-matrix/sample-file`
- `GET|POST /api/masters/cpt-credentials`
- `GET|PATCH|DELETE /api/masters/cpt-credentials/{mapping_id}`

Reporting and audit:

- `GET /api/reports/organization-summary`
- `GET /api/reports/provider-performance`
- `GET /api/reports/rule-failure-analysis`
- `GET /api/reports/claim-status-summary`
- `GET /api/reports/compliance-score-trends`
- CSV/PDF export endpoints under `/api/reports/export/...`
- `GET /api/audit-logs`
- `GET /api/audit-logs/export.csv`
- `GET /api/notifications`

## Rule Engine

Seeded and master-backed validation includes:

- `DOC-001`
- `CPT-001`
- `CRED-001`
- `POS-001`
- `DX-001`
- `SIGN-001`
- `TIME-001`
- `DLA-001`

The beta also seeds inactive roadmap placeholders to preserve the 8-rule scoring model while exposing the 19-rule structure for future activation across treatment plan, coding, billing, documentation, credential, travel, DLA-20, and fraud-detection categories.

## Quality Commands

```bash
ruff check .
pytest -vv
alembic upgrade head
```

From the repo root:

```bash
make seed-demo
scripts/smoke_test_api.sh
```

If you want the smoke test to verify the public landing page as well, set:

```bash
FRONTEND_BASE_URL=http://127.0.0.1:4173
```

## Production Hardening

Production startup now rejects:

- default JWT secret
- wildcard CORS
- empty `CORS_ALLOWED_ORIGINS`
- `DEBUG=true`
- `MFA_ENABLED=false`
- `AUTO_CREATE_TABLES=true`

## Docker

```bash
docker compose up --build
```

The primary developer workflow remains local Python venv plus local frontend dev server.
