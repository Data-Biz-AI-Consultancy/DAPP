---
name: dapp-skills
description: >-
  Use this skill when working on DAPP file-based agent skills: LocalSkillsStore
  under SKILLS_ROOT or S3SkillsStore on the private lake (SKILLS_BACKEND=s3|local),
  authenticated /skills HTTP CRUD + zip download, semantic /skills/search via lake
  skill embeddings, validation rules, and backend swap.
---

# DAPP Skills (file packages)

DAPP is the private brain for any AI. Skills are file packages the brain can load from the lake.

Authenticated HTTP registry for Cursor-style skill packages (`SKILL.md` + optional companions such as `SOUL.md` / `DESIGN.md`). Agents ingest and download via API. Storage defaults to the private lake Hermes skills prefix — not repo `.agents/skills/`. Package bytes stay on the lake/volume; semantic discovery uses `skills/_embeddings/`.

Optional first-run recommendation: after an agent reads `/openapi.json`, it can `POST /skills` with a DAPP `SKILL.md` that records the base URL, auth headers, and routes. Later sessions load that skill. Keep `DAPP_API_KEY` out of the skill files; tell later agents to read the key from the environment or a local uncommitted file. Public docs: [website/docs/getting-started.md](../../../website/docs/getting-started.md).

**Planned** lake artifacts are a separate product feature; this runbook covers the shipped `/skills` registry only.

## Ownership

- **Runtime registry** — `SKILLS_BACKEND=s3` (default): objects under `hermes/{HERMES_INSTANCE_ID}/skills/{name}/` on `LAKE_S3_BUCKET`. `SKILLS_BACKEND=local`: named volume `dapp_skills` → `/data/skills` (`SKILLS_ROOT`) as a **dev-only fallback**. Skills are a **Hermes subset**, not a top-level lake zone.
- **Coding-agent runbooks** — repo [`.agents/skills/`](../../) stay in git; they are **not** synced into the volume or lake.
- **Search index** — `hermes/{instance}/skills/_embeddings/{name}.json` (DuckDB/Python cosine); not mixed into `/memory/search`.

## Storage

| Piece | Role |
|-------|------|
| [`src/ai/skills/protocol.py`](../../../src/ai/skills/protocol.py) | `SkillsStore` Protocol (`list` / `get` / `put` / `delete` / `zip_bytes` / `zip_all_bytes`) |
| [`src/ai/skills/local.py`](../../../src/ai/skills/local.py) | `LocalSkillsStore` (filesystem under `SKILLS_ROOT`) |
| [`src/ai/skills/s3.py`](../../../src/ai/skills/s3.py) | `S3SkillsStore` (boto3 / `LAKE_S3_*`; reuses [`lake_s3`](../../../src/utils/lake_s3.py) when present) |
| [`src/ai/skills/factory.py`](../../../src/ai/skills/factory.py) | `get_skills_store()` from `SKILLS_BACKEND` + env |
| [`src/ai/skills/validation.py`](../../../src/ai/skills/validation.py) | Shared name/path/size caps (`SKILL.md` required; companions allowed) |
| [`src/ai/skills/index.py`](../../../src/ai/skills/index.py) | Upsert/delete/reindex lake skill embeddings (`encode_texts`) |
| [`src/ai/skills/search.py`](../../../src/ai/skills/search.py) | DuckDB/Python cosine over lake skill embeddings |
| Compose | `SKILLS_BACKEND=s3` default; optional `dapp_skills` volume for local fallback |

### Switch to S3

1. Ensure lake S3 is reachable (`LAKE_S3_ENDPOINT`, `LAKE_S3_ACCESS_KEY`, `LAKE_S3_SECRET_KEY`, `LAKE_S3_BUCKET`; optional `LAKE_S3_REGION`, `LAKE_S3_PATH_STYLE`). See [dapp-private-lake](../dapp-private-lake/SKILL.md).
2. Default is `SKILLS_BACKEND=s3`. Optionally set `HERMES_INSTANCE_ID` (default `default`). Use `local` + `SKILLS_ROOT` only for offline/dev.
3. Restart `dapp-api`. HTTP `/skills` contract is unchanged.
4. Misconfigured S3 → `SkillsStoreError` → HTTP **`503`** (same path as missing `SKILLS_ROOT`).

Object keys: `hermes/{instance}/skills/{name}/SKILL.md`, companions, nested scripts — same relative layout as the local volume, under the Hermes skills prefix (`skills_prefix()` in [`lake_s3`](../../../src/utils/lake_s3.py)).

## HTTP surface (all require `DAPP_API_KEY`)

Router: [`src/api/routes/skills.py`](../../../src/api/routes/skills.py), mounted in [`src/api/main.py`](../../../src/api/main.py).

| Method | Path | Purpose |
|--------|------|---------|
| `GET` | `/skills` | List `name` + `description` (frontmatter) |
| `GET` | `/skills/search` | Semantic search → `name`, `description`, `score` (register before `/{name}`) |
| `POST` | `/skills/reindex` | Rebuild lake skill embeddings from the store |
| `GET` | `/skills/download?all=true` | Zip of entire skills tree (`skills.zip`); empty store → valid empty zip (no skill dirs). Without `all=true` → `400` (per-skill is `/skills/{name}/download`). Register before `/{name}`. |
| `GET` | `/skills/{name}` | JSON `{name, description, files}` |
| `GET` | `/skills/{name}/download` | Zip of the skill package |
| `POST` | `/skills` | Upsert `{name, files: {"SKILL.md": "...", ...}}` + index sync |
| `DELETE` | `/skills/{name}` | Remove skill package + index row |

### Search index sync

On upsert, embed `name` + frontmatter description + truncated `SKILL.md` body (cap ~8k chars) into `skills/_embeddings/`. On delete, remove that object. Optional `POST /skills/reindex` rebuilds from the store. Search is **not** part of `/memory/search`.

### Validation

- `name`: lowercase letters, digits, hyphens; ≤64; no leading/trailing hyphen
- `files` must include `SKILL.md`
- Frontmatter `name` must match path `{name}` when present
- Relative paths only; reject `..`, absolute paths, symlinks
- Caps: ≤20 files, ≤256 KiB/file, ≤1 MiB total
- Companions (`SOUL.md`, `DESIGN.md`, nested scripts/docs) allowed within caps

Errors: `400` validation, `404` missing, `503` store misconfigured / IO.

### Smoke

```bash
curl -H "X-API-Key: $DAPP_API_KEY" http://localhost:8000/skills
curl -H "X-API-Key: $DAPP_API_KEY" -X POST http://localhost:8000/skills \
  -H 'Content-Type: application/json' \
  -d '{"name":"demo-skill","files":{"SKILL.md":"---\nname: demo-skill\ndescription: Demo\n---\n\n# Demo\n"}}'
curl -H "X-API-Key: $DAPP_API_KEY" \
  "http://localhost:8000/skills/search?query=demo&limit=5"
```

Related: [dapp-api-auth](../dapp-api-auth/SKILL.md), [dapp-data-plane](../dapp-data-plane/SKILL.md), [dapp-private-lake](../dapp-private-lake/SKILL.md).
