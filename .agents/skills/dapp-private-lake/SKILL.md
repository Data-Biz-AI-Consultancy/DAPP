---
name: dapp-private-lake
description: >-
  Use this skill when working on DAPP private data lake: three zones (Iceberg
  warehouse, Hermes agent support, landing raw/), SeaweedFS (local) or R2/S3 via
  LAKE_S3_*, authenticated /lake surface, Hermes backups, and MotherDuck Iceberg
  extension.
---

# DAPP Private Data Lake

DAPP is the private brain for any AI. The private lake is the value multiplier: files, tables, skills, and later artifacts the brain can see. The private default for query is lake + DuckDB. MotherDuck is an optional DWH attach.

Privately owned object lake for sensitive tabular data, Hermes agent support (skills / state / soul / ontology / backups), and schema-free landing files. Callers use HTTP + `DAPP_API_KEY` only — no raw S3 credentials to Hermes, n8n, or CDB.

**Shipped:** 100% private lake, DuckDB-powered `/lake/query`, and local structured/unstructured processing. **Planned NEXT:** artifacts on the lake (DAPP’s take on [LM-Artifacts](https://github.com/Data-Biz-AI-Consultancy/LM-Artifacts)). Public docs: [website/docs/features/artifacts.md](../../../website/docs/features/artifacts.md) under Private lake. Do not add artifact routes until they ship; live memories stay on pgvector (`POST /memory/ingest`).

## Three zones

| Zone | Prefix | Role |
|------|--------|------|
| **1 — Iceberg warehouse** | `warehouse/` | Open tabular warehouse that **extends** MotherDuck (durable Iceberg on SeaweedFS/R2/S3). Query via **DAPP-mediated DuckDB/PyIceberg** on `/lake/query` first (not native MotherDuck Iceberg attach yet). `LAKEKEEPER_URL` is optional catalog stub. |
| **2 — Hermes agents** | `hermes/{instance_id}/…` | Live lake planes (`config/`, `state/`, `skills/`, `ontology/`), park-only uploads (`backups/{ts}/`, legacy `memories/{ts}/`). HTTP stays on `/skills`, `/ontology/*`, `/memory/*`, `/state`, `/config`, `/backup`. Live `/memory` is pgvector — see [dapp-vector-memory](../dapp-vector-memory/SKILL.md). Ontology: [dapp-ontology](../dapp-ontology/SKILL.md). |
| **3 — Landing** | `raw/` | Schema-free sensitive blobs before promotion (CSV/PDF/exports), including OLAP offload under `raw/olap-offload/{ts}/`. Not Hermes tarballs; not Iceberg tables. |

### Object layout

```text
s3://dapp-private/
  warehouse/                              # Zone 1 — Iceberg (MotherDuck extension)
  hermes/
    {instance_id}/
      config/soul.json
      state/{namespace}/{key}.json
      memories/{ts}/…                     # legacy park kind=vectordb only
      skills/{name}/…                     # live SkillsStore (SKILLS_BACKEND=s3 default)
      skills/_embeddings/{name}.json
      ontology/{key}.*                    # RDF vocab + {key}.meta.json + mappings.json
      backups/{ts}/…                      # external park-only uploads
  raw/
    olap-offload/{ts}/…                   # Zone 3 — MotherDuck offload (POST /run/offload)
    ...                                   # other landing keys
```

Skills are a **Hermes subset**, not a sibling top-level zone. Live packages under `hermes/{HERMES_INSTANCE_ID}/skills/{name}/` (default instance `default`) are owned by [dapp-skills](../dapp-skills/SKILL.md) (`S3SkillsStore`). Do not invent a parallel skill registry on `/lake`.

## Env (SeaweedFS local / R2 or S3 portable)

| Variable | Role |
|----------|------|
| `LAKE_S3_ENDPOINT` | S3 API endpoint (e.g. `http://dapp-seaweed:9000` or R2/S3 URL) |
| `LAKE_S3_ACCESS_KEY` / `LAKE_S3_SECRET_KEY` | Bucket credentials (inject via secrets; never commit). Local compose examples may still use `dappminio` / `dappminio-secret` defaults. |
| `LAKE_S3_BUCKET` | Bucket name (default intent `dapp-private`) |
| `LAKE_S3_REGION` | Region string (R2 often `auto`; SeaweedFS often `us-east-1`) |
| `LAKE_S3_PATH_STYLE` | Path-style addressing (`true` for SeaweedFS S3 gateway; R2 may differ) |
| `SKILLS_BACKEND` | `s3` (default) or `local` — see [dapp-skills](../dapp-skills/SKILL.md) |
| `HERMES_INSTANCE_ID` | Hermes path segment for backups/memories/skills/ontology (default `default`) |
| `ONTOLOGY_BACKEND` | Default `lake` under `hermes/{instance}/ontology/`; `memory` for tests — see [dapp-ontology](../dapp-ontology/SKILL.md) |
| `LAKEKEEPER_URL` | Phase 1 Iceberg REST catalog (optional until Zone 1 is up) |

Shared client helper: [`src/utils/lake_s3.py`](../../../src/utils/lake_s3.py) (generic S3/boto3 path-style; no SeaweedFS-specific SDK). The lake is **required** in the stack (`dapp-seaweed` on the compose project network), but `dapp-api` has **no** `depends_on` seaweed — unreachable or misconfigured `LAKE_S3_*` → clear `/lake` `503`, not API crash.

### Local compose images

In-stack object store is **SeaweedFS** (S3-compatible gateway). No init container — bucket/bootstrap is compose/image-owned, not a separate `mc`-style service.

| Service | Role |
|---------|------|
| `dapp-seaweed` | SeaweedFS S3 gateway; volume `dapp_seaweed_data` |
| *(none)* | No init container |

Compose overrides the image command with a small `sh -c` that writes `/tmp/s3.json` then runs `exec /entrypoint.sh server …` (subcommand only — **not** `weed server`). The image `ENTRYPOINT` is already `/entrypoint.sh`; passing `weed` again exits with `unknown subcommand "weed"`.

Default **per-volume** size limit is set explicitly via `-master.volumeSizeLimitMB=30720` (~30 GiB) on the `server` command. SeaweedFS **4.57** hard-rejects higher values (`master.volumeSizeLimitMB should not exceed 30720`); that is the image default and ceiling, so 100 GiB is not achievable on this pin without a SeaweedFS upgrade that raises the OSS cap.

Swap `LAKE_S3_*` to R2 or AWS S3 when not running in-stack SeaweedFS.

### Ports (when SeaweedFS is composed)

Local and production compose both publish S3 + master/filer ops UIs (not a public product surface). Master/filer have **no product auth by default** — bind/firewall/reverse-proxy hardening is outstanding.

| Service | Typical host | Notes |
|---------|--------------|--------|
| `dapp-seaweed` S3 API | `9000` (`DAPP_SEAWEED_S3_PORT`) | Internal DNS e.g. `http://dapp-seaweed:9000` |
| `dapp-seaweed` master UI | `9333` (`DAPP_SEAWEED_MASTER_PORT`) | Ops UI; no auth by default |
| `dapp-seaweed` filer UI | `8888` (`DAPP_SEAWEED_FILER_PORT`) | Ops UI; no auth by default |

Exact publish flags live in root compose files owned by infra — do not add `depends_on: dapp-seaweed` to `dapp-api`; lake routes return `503` when the store is unreachable.

### DuckDB official UI (local compose only)

Service **`dapp-duckdb-ui`** ([`src/lake/duckdb_ui.py`](../../../src/lake/duckdb_ui.py)) runs DuckDB’s built-in UI with `httpfs` (+ optional `iceberg`) preconfigured from `LAKE_S3_*`, same S3 semantics as [`run_lake_query`](../../../src/lake/service.py). Open **`http://localhost:4213`** after `docker compose up` (override host port with `DAPP_DUCKDB_UI_PORT`). DuckDB binds localhost inside the container; a small TCP proxy publishes `0.0.0.0:4213` so Docker port mapping works.

Lake credentials are a temporary DuckDB **`CREATE SECRET dapp_lake`** (not session `SET` alone) so **notebook connections** can read `s3://$LAKE_S3_BUCKET/...`. Boot also best-effort seeds `raw/samples/demo.csv`.

DuckDB cannot `ATTACH` an S3 *bucket*. The sidecar opens a local catalog file as the **primary** database (`/tmp/dapp_private.duckdb` from `LAKE_S3_BUCKET`) so the UI is not cluttered with a spare `memory` DB. Zone schemas `raw` / `warehouse` / `hermes` each expose `.objects` plus tabular views (e.g. `raw.samples_demo`). Restart the UI container to refresh views after new uploads.

| Surface | Auth | Scope |
|---------|------|--------|
| `POST /lake/query` | `DAPP_API_KEY` | Read-only `SELECT`/`WITH` from callers (n8n, Hermes) |
| DuckDB UI `:4213` | **None** (local ops) | Full interactive SQL in the UI session — **not** for production publish by default |

Not included in [`docker-compose.production.yml`](../../../docker-compose.production.yml). First boot may download DuckDB extensions (`ui`, `httpfs`) — requires outbound network in the container.

```sql
-- in the DuckDB UI notebook (Attached Databases → dapp_private)
SHOW DATABASES;
SELECT * FROM raw.objects;
SELECT * FROM raw.samples_demo;
SELECT * FROM warehouse.objects;
```

## HTTP surface (`/lake`)

Protected like `/skills` / `/memory` / `/run` — see [dapp-api-auth](../dapp-api-auth/SKILL.md).

Router: [`src/api/routes/lake.py`](../../../src/api/routes/lake.py) → thin ops in [`src/lake/service.py`](../../../src/lake/service.py) → [`src/utils/lake_s3.py`](../../../src/utils/lake_s3.py). Graceful `503` when `LAKE_S3_*` missing or store unreachable (API does not crash).

| Method | Path | Notes |
|--------|------|--------|
| `GET` | `/lake/health` | S3 / Lakekeeper readiness (no secrets) |
| `PUT` | `/lake/objects` | Multipart put under `raw/{key}` (POST multipart removed) |
| `POST` | `/lake/objects/json` | JSON put (`content_base64` or `content_text`) |
| `GET` | `/lake/objects` | List under `raw/` (+ optional `prefix`) |
| `GET` | `/lake/objects/{key}` | Download landing object |
| `POST` | `/lake/query` | Read-only DuckDB SQL (`SELECT`/`WITH`) against lake S3; Iceberg optional |

### Smoke

```bash
curl -H "X-API-Key: $DAPP_API_KEY" http://localhost:8000/lake/health
curl -H "X-API-Key: $DAPP_API_KEY" "http://localhost:8000/lake/objects?prefix="
```

## Hermes park uploads (OpenAPI **AI**)

Park-only uploads are on `/backup` (OpenAPI **AI**, not Lake). Object keys stay under `hermes/{id}/…` on the lake. Clone/export a Hermes instance via per-plane AI surfaces (`/memory/export`, `/ontology` + export + mappings, `/state/export`, `/skills/download`, `/config/soul`) — there is no bundled snapshot route.

| Method | Path | Notes |
|--------|------|--------|
| `POST` | `/backup` | Multipart park-only: `instance_id`, `kind=hermes` or legacy `vectordb` park (**reject `kind=dapp`**), `archive`, optional `manifest` |
| `GET` | `/backup` | List prefixes; optional `instance_id`, `kind` |

- External park-only uploads: `POST /backup` with `kind=hermes` or legacy `kind=vectordb` (dump parking only). **`kind=dapp` is rejected.**
- Live state/soul/skills are lake subsets under `hermes/{id}/…` — see [dapp-lake-memory](../dapp-lake-memory/SKILL.md). Live memories are centralized in pgvector ([dapp-vector-memory](../dapp-vector-memory/SKILL.md)).

## MotherDuck + Iceberg (Zone 1)

- MotherDuck is an optional DWH attach for existing [`/run/*`](../dapp-motherduck-olap/SKILL.md) pipelines (`src/olap/`). Private default remains lake + DuckDB. Public docs: [website/docs/motherduck.md](../../../website/docs/motherduck.md) under [website/docs/managed-analytics.md](../../../website/docs/managed-analytics.md).
- **Offload** (`POST /run/offload`) copies MotherDuck tables into the lake landing zone `raw/olap-offload/{ts}/` (Parquet/JSONL), bringing warehouse results home to the lake. This is **not** Hermes park-upload (`POST /backup`) and **not** ops-Postgres reverse ETL.
- Iceberg on `warehouse/` is the **owned storage extension** for private/portable tables.
- **Locked bridge:** DAPP-mediated DuckDB (httpfs / optional iceberg extension) on `/lake/query`. Native MotherDuck Iceberg attach is a later option, not required for Phase 1.
- Object store: **SeaweedFS** in local/production compose (`dapp-seaweed`, volume `dapp_seaweed_data`, endpoint `http://dapp-seaweed:9000`). Swap to Cloudflare R2 / AWS S3 by changing `LAKE_S3_*` only. App stays generic S3 (path-style boto3).
- `LAKEKEEPER_URL`: optional Iceberg REST catalog stub (Lakekeeper not started in default compose — avoids CI/Postgres coupling). Warehouse keys still use `warehouse/`.
- Promotion path: curated `raw/` → Iceberg tables (manual or small job); do not dual-write OLAP unless explicitly decided.

### Park-upload kinds (`POST /backup`)

| `kind` | Prefix | Source |
|--------|--------|--------|
| `hermes` | `hermes/{id}/backups/{ts}/` | External Hermes `/opt/data` archives |
| `vectordb` (legacy park kind) | `hermes/{id}/memories/{ts}/` | External dump parking only — not a live memory store |

## Hard rules

- No shared lake credentials with callers or Hermes beyond `DAPP_API_KEY`.
- Do not replace MotherDuck compute with Spark; do not add lakeFS/Ceph for this scale.
- Repo [`.agents/skills/`](../../) coding runbooks are **not** lake objects; runtime skills are `/skills` → local volume or `hermes/{instance}/skills/` (Hermes subset).

Release note: MinIO → SeaweedFS lake + skills nested under Hermes (`hermes/{instance}/skills/`) shipped via #15/#16; this `feat:` commit is the Conventional Commits marker for semantic-release.

Related: [dapp-data-plane](../dapp-data-plane/SKILL.md), [dapp-skills](../dapp-skills/SKILL.md), [dapp-ontology](../dapp-ontology/SKILL.md), [dapp-api-auth](../dapp-api-auth/SKILL.md), [dapp-motherduck-olap](../dapp-motherduck-olap/SKILL.md).
