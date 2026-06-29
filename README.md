# AI-Powered Healthcare Compliance & Documentation Audit Platform

Prepared for Hopkins Consulting & Co. and Asha F. Hopkins, LICSW.

This repository contains the final beta delivery build of the AI-Powered Healthcare Compliance & Documentation Audit Platform. It supports a complete local demo workflow across the public landing experience, invitation-based access, organization onboarding, authentication, RBAC, providers, patients, claims, OCR, validation, AI findings, reviewer decisions, reports, notifications, audit logs, and exports.

## Project Overview

The platform audits behavioral health claim documentation against configurable compliance rules and master data. It is designed to support Super Admin platform management and organization-scoped operational workflows for healthcare compliance teams.

## Client Context

- Client: Hopkins Consulting & Co.
- Prepared for: Asha F. Hopkins, LICSW
- Delivery phase: Beta hardening for client beta/UAT

## Key Features

- JWT authentication with optional MFA
- Public landing page and invitation-based signup/request-access flow
- Public organization registration workflow with pending review
- Password reset, change password, and first-time password setup
- RBAC with Super Admin and organization-scoped roles
- Organization management and team management
- Provider and patient management
- Claim intake, document upload, OCR, validation, AI findings, and reviewer decision workflow
- BHS Matrix and CPT-to-Credential masters
- Reports, analytics, PDF/CSV exports
- Notifications and audit logging
- Demo seed data and smoke test automation

## Architecture Summary

- `backend/`: FastAPI, SQLAlchemy, Alembic, PostgreSQL
- `frontend/`: React, TypeScript, Vite, Tailwind, TanStack Router
- `docs/`: sample documents, UAT cases, demo script, delivery checklist
- `scripts/`: smoke test and demo seed utilities

## Tech Stack

- FastAPI
- SQLAlchemy 2.x
- Alembic
- PostgreSQL 16
- React 19
- TypeScript
- Vite
- Tailwind CSS
- Axios

## Repository Layout

- `backend/`
- `frontend/`
- `docs/`
- `scripts/`
- `docker-compose.yml`
- `Makefile`

## Local Demo Credentials

- Email: `admin@example.com`
- Password: `Admin123!`

These credentials are for local demo mode only.

## Local Setup

### 1. Start PostgreSQL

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

### 2. Backend Setup

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
alembic upgrade head
uvicorn app.main:app --host 0.0.0.0 --port 8001 --reload
```

Backend API base:

```text
http://localhost:8001/api
```

OpenAPI docs:

```text
http://localhost:8001/docs
```

### 3. Frontend Setup

Set `frontend/.env`:

```bash
VITE_API_BASE_URL=http://localhost:8001/api
```

Run the frontend:

```bash
cd frontend
npm install
npm run dev
```

Frontend typically runs on:

- `http://localhost:5173`
- or `http://localhost:8080` if the local Vite setup is configured that way

### 4. Database and Migration Commands

```bash
cd backend
source .venv/bin/activate
alembic upgrade head
```

## Seed Demo Data

From the project root:

```bash
make seed-demo
```

This is idempotent and seeds:

- demo master data
- demo providers
- demo patients
- compliant and failing demo claims
- sample claim documents
- validated AI findings

## Smoke Test

From the project root:

```bash
scripts/smoke_test_api.sh
```

The smoke test verifies:

- public landing page health check when `FRONTEND_BASE_URL` is provided
- public organization registration
- login and optional MFA
- dashboard
- optional Super Admin organization creation
- provider/patient/claim creation
- document upload
- OCR status
- validation and AI findings
- reviewer decision
- claim PDF
- reports
- notifications
- audit logs
- dashboard update

## Docker Compose

```bash
docker compose up --build
```

The current compose file supports:

- `postgres`
- `backend`
- `frontend`

The local venv workflow remains the primary development path.

## Make Commands

```bash
make db-start
make backend
make frontend
make test-backend
make build-frontend
make smoke-test
make seed-demo
```

## Documentation

- UAT cases: [docs/UAT_TEST_CASES.md](docs/UAT_TEST_CASES.md)
- Demo flow: [docs/HOPKINS_DEMO_SCRIPT.md](docs/HOPKINS_DEMO_SCRIPT.md)
- Delivery checklist: [docs/CLIENT_DELIVERY_CHECKLIST.md](docs/CLIENT_DELIVERY_CHECKLIST.md)

## Production Environment Checklist

- Set `DEBUG=false`
- Set `ENVIRONMENT=production`
- Use a non-default `JWT_SECRET_KEY`
- Set `AUTO_CREATE_TABLES=false`
- Set `MFA_ENABLED=true`
- Restrict `CORS_ALLOWED_ORIGINS`
- Configure SMTP
- Configure managed PostgreSQL backups
- Configure Azure OCR / OpenAI integrations if production AI services are required

## HIPAA-Aligned Design Note

This beta is designed with HIPAA-aligned controls in mind, including authenticated access, RBAC, organization scoping, audit logging, password hashing, and restricted export access. It is not a standalone HIPAA certification artifact. Production deployment still requires customer-specific infrastructure, access control, retention, monitoring, encryption, and BAA review.

## Known Limitations

- OCR is optimized for local demo mode and best-effort extraction; production OCR integration remains configurable.
- DOCX support is basic text extraction only; advanced formatting, tables, and embedded images are not parsed in beta mode.
- Notification delivery is in-app; email/SMS delivery is not fully integrated.
- PDF generation is functional for beta/demo use but not yet branded for final client production output.
- Excel export is not implemented in this beta; CSV and PDF exports are the supported delivery formats.
- Browser-native confirmation dialogs remain in some destructive flows.
- Production deployment automation is documented but not fully provisioned in this repository.

## Verified Beta Flows

- Public landing page with `Login`, `Sign Up / Request Access`, and `Create Organization`
- Super Admin flow: dashboard, organizations, users & access, masters, reports, notifications, audit logs
- Organization Admin flow: team management, providers, patients, claims, reports, notifications, audit logs
- Claim Analyst flow: create claim, upload document, OCR visibility, validation, AI findings, reviewer decision, claim PDF, reporting updates

## Recommended Beta Deployment Target

Recommended next-step deployment target:

- Backend: Azure Container Apps or Azure App Service
- Database: Azure Database for PostgreSQL Flexible Server
- File storage: Azure Blob Storage
- OCR/AI: Azure Document Intelligence and Azure OpenAI, if approved by client security review

## Demo Flow

Use the demo script here:

[docs/HOPKINS_DEMO_SCRIPT.md](docs/HOPKINS_DEMO_SCRIPT.md)
