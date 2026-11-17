# Docker

Canonical container definitions for the DAPP stack.

| File | Role |
|------|------|
| [`Dockerfile`](Dockerfile) | `dapp-api` image (FastAPI, dlt/dbt, CPU torch + sentence-transformers) |
| [`docker-compose.yml`](docker-compose.yml) | Local build of `dapp-api` + `dapp-db` on `jager_network` |
| [`docker-compose.production.yml`](docker-compose.production.yml) | **Prod / Den**: pull GHCR image, join `jager_network` |

Build context is always the **repository root** so `COPY src` / `COPY db` resolve correctly.

## Local usage

Local compose joins the external Docker network `jager_network` so Jager n8n can reach `http://dapp-api:8000` (container port). Host smoke tests still use `localhost:8002`.

From repo root:

```bash
cp .env.example .env
docker network create jager_network || true
docker compose up -d --build
# equivalent:
docker compose -f docker/docker-compose.yml up -d --build
```

| Service | Host port | Bridge DNS (on `jager_network`) |
|---------|-----------|----------------------------------|
| `dapp-api` | `8002` | `dapp-api:8000` |
| `dapp-db` | `5434` | `dapp-db:5432` |

After the first volume boots, stamp Alembic once: `./src/ai/vectordb/migrate.sh stamp head`.

`dapp-api` lazy-loads the local embedding model. Weights cache in the `dapp_hf_cache` volume (`HF_HOME=/models/huggingface`). `mem_limit` defaults to `4g` (`DAPP_API_MEM_LIMIT`) for an 8 GB DAPP-only host. The image installs CPU torch (`uv --torch-backend cpu`).

### Alongside Jager n8n

1. Create `jager_network` (once).
2. Start Jager app stack (`db` + `n8n`) so n8n is on that network.
3. Start this DAPP stack (above).
4. Set the **same** `DAPP_API_KEY` in Jager `.env` (n8n) and DAPP `.env`.
5. From n8n: `wget -qO- http://dapp-api:8000/healthz` (or re-run the MotherDuck ingest workflow).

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
