# DAPP

Headless data control plane for the Jager ecosystem (VectorDB, MotherDuck OLAP, and API). MCP is deferred.

**Repo:** [Data-Biz-AI-Consultancy/DAPP](https://github.com/Data-Biz-AI-Consultancy/DAPP)

## Responsibilities

1. **PG Vector** — dedicated VectorDB (Notion and other sources; distillation + episodic memories)
2. **MotherDuck control plane** — dlt / dbt / ML ownership of OLAP
3. **API** — the only way other apps (Jager n8n, CDB, etc.) interact with (1) and (2)

Callers use authenticated HTTP only. Memory data is **not** migrated from Jager — re-ingest into the empty VectorDB.

## Local stack

```bash
cp .env.example .env
docker compose up -d --build
curl http://localhost:8002/healthz
curl -X POST http://localhost:8002/memory/embed -H "X-API-Key: $DAPP_API_KEY"
```

| Service | Host port | Notes |
|---------|-----------|--------|
| `dapp-api` | `8002` | FastAPI (`src/api`) |
| `dapp-db` | `5434` | pgvector Postgres; schemas from [`sql/init/`](sql/init/) |

## Auth

All non-health routes require `X-API-Key: $DAPP_API_KEY`.

## Layout

- `src/api/` — FastAPI control plane
- `src/olap/`, `src/dbt/`, `src/ml/` — MotherDuck pipelines (to be moved from Jager `src/dapp`)
- `sql/init/` — empty memory schemas (`m_staging`, `m_embeddings`, `m_fact`, `m_episodic`)
- [`.agents/skills/dapp-data-plane/SKILL.md`](.agents/skills/dapp-data-plane/SKILL.md) — agent runbook

## Tests

```bash
pip install -r requirements.txt
pytest
```
