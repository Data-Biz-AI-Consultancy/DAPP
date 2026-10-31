# Docker

Canonical container definitions for the DAPP stack.

| File | Role |
|------|------|
| [`Dockerfile`](Dockerfile) | `dapp-api` image (FastAPI + dlt/dbt/ML deps) |
| [`docker-compose.yml`](docker-compose.yml) | Local build of `dapp-api` + `dapp-db` |
| [`docker-compose.production.yml`](docker-compose.production.yml) | **Prod / Den**: pull GHCR image, join `jager_network` |

Build context is always the **repository root** so `COPY src` / `COPY db` resolve correctly.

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

## Production / Den usage

Den (or any VPS) should **pull** the GHCR image — not rebuild the API:

```bash
# After sparse-checkout of this tag (needs docker/ + src/ai/vectordb/)
docker network create jager_network || true
export DAPP_IMAGE_TAG=v1.0.0   # or production
# set DAPP_API_KEY, MOTHERDUCK_TOKEN, POSTGRES_PASSWORD (see .env.production.example)
docker compose -f docker/docker-compose.production.yml -p dapp up -d
curl -fsS http://localhost:8002/healthz
curl -fsS http://localhost:8002/readyz
```

- VectorDB is **not** published on the host (bridge-only).
- `DAPP_ENV=production` rejects weak/default API keys.
- See [`.env.production.example`](../.env.production.example).

## GHCR tags

| Tag | When |
|-----|------|
| `staging`, `sha-<short>`, `sha-<full>` | After CI passes on push to `main` |
| `production`, `latest`, `vX.Y.Z` | After manual [Release](../.github/workflows/release.yml) |

```bash
docker pull ghcr.io/data-biz-ai-consultancy/dapp:staging
docker pull ghcr.io/data-biz-ai-consultancy/dapp:production
```

Ensure the Den runner PAT can `docker pull` private GHCR packages for this org.
