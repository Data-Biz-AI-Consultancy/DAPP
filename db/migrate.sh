#!/usr/bin/env bash
# VectorDB Alembic wrapper — uses DATABASE_URL / VECTOR_DATABASE_URL (not SOURCE_DATABASE_URL).
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT/db"

if [[ -z "${DATABASE_URL:-}" && -z "${VECTOR_DATABASE_URL:-}" ]]; then
  export DATABASE_URL="postgresql://dapp:dapp@localhost:5434/dapp"
fi

exec alembic -c alembic.ini "$@"
