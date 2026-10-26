# Docker

Canonical container definitions for the DAPP stack.

| File | Role |
|------|------|
| [`Dockerfile`](Dockerfile) | `dapp-api` image (FastAPI + dlt/dbt/ML deps) |
| [`docker-compose.yml`](docker-compose.yml) | Local `dapp-api` + `dapp-db` (pgvector) |

Build context is always the **repository root** so `COPY src` / `COPY sql` resolve correctly.

## Local usage

From repo root:

```bash
cp .env.example .env
docker compose up -d --build
# equivalent:
docker compose -f docker/docker-compose.yml up -d --build
```

| Service | Host port |
|---------|-----------|
| `dapp-api` | `8002` |
| `dapp-db` | `5434` |

CI validates compose config and builds the image — see [`.github/workflows/ci.yml`](../.github/workflows/ci.yml).
