#!/bin/sh
set -eu
: "${DATABASE_URL:?DATABASE_URL is required}"
: "${SECRET_KEY:?SECRET_KEY is required}"
: "${HOSPITAL_ID:?HOSPITAL_ID is required}"
: "${LICENSE_PUBLIC_KEY:?LICENSE_PUBLIC_KEY is required}"
: "${HMS_ADMIN_EMAIL:?HMS_ADMIN_EMAIL is required}"
# Explicit release steps: migrations and an idempotent, production-only setup.
# A failed migration/license/setup prevents the API from accepting traffic.
RUNTIME_DATABASE_URL=$DATABASE_URL
if [ -n "${HMS_MIGRATION_DATABASE_URL:-}" ]; then
  export DATABASE_URL="$HMS_MIGRATION_DATABASE_URL"
fi
python -m alembic upgrade head
python -m app.scripts.provision_hospital --profile /app/hospital.json
export DATABASE_URL="$RUNTIME_DATABASE_URL"
unset HMS_MIGRATION_DATABASE_URL RUNTIME_DATABASE_URL HMS_ADMIN_PASSWORD
exec python -m uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}"
