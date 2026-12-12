---
name: dapp-private-lake
description: >-
  Use this skill when working on DAPP private data lake: three zones (Iceberg
  warehouse, Hermes agent support, landing raw/), MinIO/R2 via LAKE_S3_*,
  authenticated /lake surface, Hermes backups, and MotherDuck Iceberg extension.
---

# DAPP Private Data Lake

Privately owned object lake beside MotherDuck for sensitive tabular data, Hermes agent support (memories / skills / backups), and schema-free landing files. Callers use HTTP + `DAPP_API_KEY` only — no raw S3 credentials to Hermes, n8n, or CDB.

## Three zones

| Zone | Prefix | Role |
|------|--------|------|
| **1 — Iceberg warehouse** | `warehouse/` | Open tabular warehouse that **extends** MotherDuck (durable Iceberg on MinIO/R2). Query via **DAPP-mediated DuckDB/PyIceberg** on `/lake/query` first (not native MotherDuck Iceberg attach yet). `LAKEKEEPER_URL` is optional catalog stub. |
| **2 — Hermes agents** | `hermes/{instance_id}/…` | **Both** instance backups (`backups/{ts}/…`) **and** VectorDB dumps (`memories/{ts}/…` or `backups/vectordb/`). Live skills stay on `/skills`; live memories on `/memory/*`. |
| **3 — Landing** | `raw/` | Schema-free sensitive blobs before promotion (CSV/PDF/exports). Not Hermes tarballs; not Iceberg tables. |

### Object layout

```text
s3://dapp-private/
  warehouse/                              # Zone 1 — Iceberg (MotherDuck extension)
  hermes/
    {instance_id}/
      backups/{ts}/opt-data.tar.zst + manifest.json
      memories/...
      skills/...                          # optional versioned archives
  skills/{name}/...                       # live SkillsStore when SKILLS_BACKEND=s3
  raw/...                                 # Zone 3 — landing
```

Live skill packages under `skills/{name}/` are owned by [dapp-skills](../dapp-skills/SKILL.md) (`S3SkillsStore`). Do not invent a parallel skill registry on `/lake`.

## Env (MinIO local / R2 portable)

| Variable | Role |
|----------|------|
| `LAKE_S3_ENDPOINT` | S3 API endpoint (e.g. `http://dapp-minio:9000` or R2 URL) |
| `LAKE_S3_ACCESS_KEY` / `LAKE_S3_SECRET_KEY` | Bucket credentials (inject via secrets; never commit) |
| `LAKE_S3_BUCKET` | Bucket name (default intent `dapp-private`) |
| `LAKE_S3_REGION` | Region string (R2 often `auto`; MinIO often `us-east-1`) |
| `LAKE_S3_PATH_STYLE` | Path-style addressing (`true` for MinIO; R2 may differ) |
| `SKILLS_BACKEND` | `local` (default) or `s3` — see [dapp-skills](../dapp-skills/SKILL.md) |
| `LAKEKEEPER_URL` | Phase 1 Iceberg REST catalog (optional until Zone 1 is up) |

Shared client helper (when present): [`src/utils/lake_s3.py`](../../../src/utils/lake_s3.py). Compose may add `dapp-minio` on `jager_network`; MinIO must stay optional at API boot (missing lake → clear `503`, not crash).

### Local compose images

Official `docker.io/minio/minio` and `minio/mc` were removed from Docker Hub (pull denied / 404). Local/production compose therefore pins:

| Service | Image |
|---------|--------|
| `dapp-minio` | `alpine/minio:RELEASE.2025-10-15T17-29-55Z` (`user: "0:0"`, wget healthcheck) |
| `dapp-minio-init` | `bitnamilegacy/minio-client:2025.7.21-debian-12-r3` |

Swap `LAKE_S3_*` to R2/S3 and omit these services when not running in-stack MinIO.

### Ports (when MinIO is composed)

| Service | Typical host | Notes |
|---------|--------------|--------|
| `dapp-minio` S3 API | `9000` (override via compose/env) | Internal DNS e.g. `dapp-minio:9000` |
| MinIO console | often `9001` | Local ops only; not a public product surface |

Exact publish flags live in root compose files owned by infra — do not hard-require MinIO for `dapp-api` health.

## HTTP surface (`/lake`)

Protected like `/skills` / `/memory` / `/run` — see [dapp-api-auth](../dapp-api-auth/SKILL.md).

Router: [`src/api/routes/lake.py`](../../../src/api/routes/lake.py) → thin ops in [`src/lake/service.py`](../../../src/lake/service.py) → [`src/utils/lake_s3.py`](../../../src/utils/lake_s3.py). Graceful `503` when `LAKE_S3_*` missing (API does not crash).

| Method | Path | Notes |
|--------|------|--------|
| `GET` | `/lake/health` | S3 / Lakekeeper readiness (no secrets) |
| `POST` | `/lake/backups` | Multipart: `instance_id`, `kind=hermes\|vectordb`, `archive`, optional `manifest`. `hermes` → `backups/{ts}/`; `vectordb` → `memories/{ts}/` |
| `GET` | `/lake/backups` | List prefixes; optional `instance_id`, `kind` |
| `POST`/`PUT` | `/lake/objects` | Multipart put under `raw/{key}` |
| `POST` | `/lake/objects/json` | JSON put (`content_base64` or `content_text`) |
| `GET` | `/lake/objects` | List under `raw/` (+ optional `prefix`) |
| `GET` | `/lake/objects/{key}` | Download landing object |
| `GET` | `/lake/query` | Query readiness when S3 configured |
| `POST` | `/lake/query` | Read-only DuckDB SQL (`SELECT`/`WITH`) against lake S3; Iceberg optional |

### Smoke

```bash
curl -H "X-API-Key: $DAPP_API_KEY" http://localhost:8000/lake/health
curl -H "X-API-Key: $DAPP_API_KEY" "http://localhost:8000/lake/objects?prefix="
```

## Hermes backups

- Source of truth for instance restore: Hermes `/opt/data` (e.g. la-passione `hermes_data` volume).
- Upload **via DAPP HTTP only** (`POST /lake/backups`) — Hermes cron/clients hold `DAPP_API_KEY`, not bucket keys.
- Artifact pair: compressed `opt-data` archive + `manifest.json` (instance id, timestamp, kind).
- VectorDB dumps: `kind=vectordb` → `hermes/{id}/memories/{ts}/`; live VectorDB remains [`/memory/*`](../dapp-vector-memory/SKILL.md).

## MotherDuck + Iceberg (Zone 1)

- MotherDuck stays the managed OLAP compute/control plane for existing [`/run/*`](../dapp-motherduck-olap/SKILL.md) pipelines (`src/olap/`). **`/run/*` is unchanged.**
- Iceberg on `warehouse/` is the **owned storage extension** for private/portable tables.
- **Locked bridge:** DAPP-mediated DuckDB (httpfs / optional iceberg extension) on `/lake/query`. Native MotherDuck Iceberg attach is a later option, not required for Phase 1.
- Object store: **MinIO** single-node in compose (`dapp-minio` via `alpine/minio` RELEASE + Bitnami Legacy `mc`; official Hub `minio/*` gone). Swap to Cloudflare R2 / AWS S3 by changing `LAKE_S3_*` only (SeaweedFS not chosen).
- `LAKEKEEPER_URL`: optional Iceberg REST catalog stub (Lakekeeper not started in default compose — avoids CI/Postgres coupling). Warehouse keys still use `warehouse/`.
- Promotion path: curated `raw/` → Iceberg tables (manual or small job); do not dual-write OLAP unless explicitly decided.

### Hermes memory kinds

| `kind` | Prefix | Source |
|--------|--------|--------|
| `hermes` | `hermes/{id}/backups/{ts}/` | Hermes `/opt/data` instance restore units |
| `vectordb` | `hermes/{id}/memories/{ts}/` | DAPP VectorDB dumps (`pg_dump` / exports); list also accepts `backups/vectordb/` |

## Hard rules

- No shared lake credentials with Jager, CDB, or Hermes beyond `DAPP_API_KEY`.
- Do not replace MotherDuck compute with Spark; do not add lakeFS/Ceph for this scale.
- Repo [`.agents/skills/`](../../) coding runbooks are **not** lake objects; runtime skills are `/skills` → local volume or `skills/` prefix.

Related: [dapp-data-plane](../dapp-data-plane/SKILL.md), [dapp-skills](../dapp-skills/SKILL.md), [dapp-api-auth](../dapp-api-auth/SKILL.md), [dapp-motherduck-olap](../dapp-motherduck-olap/SKILL.md).
