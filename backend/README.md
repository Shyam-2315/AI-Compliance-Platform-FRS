# AI Compliance Platform Backend

FastAPI POC backend for an AI-powered healthcare compliance and documentation audit platform.

## Stack

- FastAPI
- SQLAlchemy 2.0
- Alembic
- PostgreSQL
- Pydantic v2
- JWT authentication
- passlib bcrypt password hashing
- pytest
- ruff

## Setup

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
```

Set `DATABASE_URL` in `.env` for PostgreSQL, then run:

```bash
alembic upgrade head
uvicorn app.main:app --reload
```

The app also supports `AUTO_CREATE_TABLES=true` for POC startup initialization.

## Seed User

Default seed values:

- Organization: `Acme Behavioral Health`
- Email: `admin@example.com`
- Password: `Admin123!`

Login:

```bash
curl -X POST http://localhost:8000/api/auth/login \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=admin@example.com&password=Admin123!"
```

## Core Endpoints

- `POST /api/auth/login`
- `GET /api/auth/me`
- `GET|POST /api/providers`
- `GET|PATCH|DELETE /api/providers/{provider_id}`
- `GET|POST /api/patients`
- `GET|PATCH|DELETE /api/patients/{patient_id}`
- `GET|POST /api/claims`
- `GET|PATCH|DELETE /api/claims/{claim_id}`
- `POST /api/claims/{claim_id}/documents`
- `POST /api/claims/{claim_id}/validate`
- `POST /api/claims/{claim_id}/review`
- `GET /api/dashboard/summary`

## Rule Engine

Seeded default rules:

- `DOC-001` required documents uploaded
- `CPT-001` CPT code present
- `CRED-001` provider license allowed
- `POS-001` place of service valid
- `DX-001` diagnosis code present
- `SIGN-001` signature present
- `TIME-001` duration/unit validation
- `DLA-001` DLA-20 alignment present

## Quality

```bash
ruff check .
pytest
```

## Docker

```bash
docker build -t ai-compliance-backend .
docker run --env-file .env -p 8000:8000 ai-compliance-backend
```
