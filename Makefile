SHELL := /bin/bash

.PHONY: db-start backend frontend test-backend test-frontend build-frontend smoke-test seed-demo

db-start:
	@if docker inspect ai_compliance_postgres >/dev/null 2>&1; then \
		docker start ai_compliance_postgres >/dev/null; \
	else \
		docker run --name ai_compliance_postgres \
			-e POSTGRES_USER=postgres \
			-e POSTGRES_PASSWORD=postgres \
			-e POSTGRES_DB=ai_compliance \
			-p 5432:5432 \
			-d postgres:16 >/dev/null; \
	fi

backend: db-start
	cd backend && source .venv/bin/activate && alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8001 --reload

frontend:
	cd frontend && npm install && npm run dev

test-backend: db-start
	cd backend && source .venv/bin/activate && ruff check . && pytest -vv && alembic upgrade head

test-frontend:
	cd frontend && npm install && npm run build

build-frontend: test-frontend

smoke-test:
	bash scripts/smoke_test_api.sh

seed-demo:
	cd backend && source .venv/bin/activate && cd .. && python scripts/seed_demo_data.py
