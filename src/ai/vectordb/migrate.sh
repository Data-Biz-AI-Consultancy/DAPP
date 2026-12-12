#!/usr/bin/env bash
# VectorDB schema Alembic wrapper (src/ai/vectordb/) — DATABASE_URL / VECTOR_DATABASE_URL only.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../../.." && pwd)"
cd "$ROOT/src/ai/vectordb"

# env.py imports db_url from the alembic/ package dir (not on default sys.path).
export PYTHONPATH="$ROOT/src/ai/vectordb/alembic${PYTHONPATH:+:$PYTHONPATH}"

if [[ -z "${DATABASE_URL:-}" && -z "${VECTOR_DATABASE_URL:-}" ]]; then
  export DATABASE_URL="postgresql://dapp:dapp@localhost:5432/memories"
fi

exec alembic -c alembic.ini "$@"
