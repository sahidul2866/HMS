#!/bin/sh
set -eu
: "${DATABASE_URL:?DATABASE_URL is required}"
: "${SECRET_KEY:?SECRET_KEY is required}"
: "${HOSPITAL_ID:?HOSPITAL_ID is required}"
: "${LICENSE_PUBLIC_KEY:?LICENSE_PUBLIC_KEY is required}"
: "${HMS_ADMIN_EMAIL:?HMS_ADMIN_EMAIL is required}"
# Explicit release steps: migrations and an idempotent, production-only setup.
# A failed migration/license/setup prevents the API from accepting traffic.
python -m alembic upgrade head
python -m app.scripts.provision_hospital --profile /app/hospital.json
exec python -m uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}"
