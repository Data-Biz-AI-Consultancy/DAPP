#!/usr/bin/env bash
# Docker first-boot: POSTGRES_DB (`dapp`) holds schema `memories`.
# Table DDL is applied by the API (src/ai/vectordb/bootstrap.py) on first use.
set -euo pipefail

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<'SQL'
CREATE SCHEMA IF NOT EXISTS memories;
CREATE EXTENSION IF NOT EXISTS vector SCHEMA memories;
DROP SCHEMA IF EXISTS public CASCADE;
SQL
