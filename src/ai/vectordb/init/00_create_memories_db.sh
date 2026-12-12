#!/usr/bin/env bash
# Docker first-boot: keep POSTGRES_DB (`dapp`) empty; put memory DDL in `memories`.
# Official image runs only top-level scripts in /docker-entrypoint-initdb.d (not subdirs).
set -euo pipefail

MEMORIES_DB="${MEMORIES_DATABASE:-memories}"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" \
  -c "CREATE DATABASE ${MEMORIES_DB};"

for sql in "${SCRIPT_DIR}/memory"/*.sql; do
  echo "Applying $(basename "$sql") → database ${MEMORIES_DB}"
  psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$MEMORIES_DB" -f "$sql"
done
