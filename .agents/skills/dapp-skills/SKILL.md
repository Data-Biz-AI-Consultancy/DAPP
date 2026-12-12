---
name: dapp-skills
description: >-
  Use this skill when working on DAPP file-based agent skills: LocalSkillsStore under
  SKILLS_ROOT (/data/skills volume), authenticated /skills HTTP CRUD + zip download,
  validation rules, and the planned object-store backend swap via SkillsStore.
---

# DAPP Skills (file packages)

Authenticated HTTP registry for Cursor-style skill packages (`SKILL.md` + optional companions). Agents ingest and download via API; storage is a Docker volume on `dapp-api` (not VectorDB, not repo `.agents/skills/`).

## Ownership

- **Runtime registry** — named volume `dapp_skills` → `/data/skills` (`SKILLS_ROOT`).
- **Coding-agent runbooks** — repo [`.agents/skills/`](../../) stay in git; they are **not** synced into the volume.
- No Postgres / Alembic for skills in v1.

## Storage

| Piece | Role |
|-------|------|
| [`src/ai/skills/protocol.py`](../../../src/ai/skills/protocol.py) | `SkillsStore` Protocol (`list` / `get` / `put` / `delete` / `zip_bytes`) |
| [`src/ai/skills/local.py`](../../../src/ai/skills/local.py) | `LocalSkillsStore` (v1 filesystem) |
| [`src/ai/skills/factory.py`](../../../src/ai/skills/factory.py) | `get_skills_store()` from `SKILLS_ROOT` |
| Compose | `dapp_skills:/data/skills` + `SKILLS_ROOT=/data/skills` |

Later: swap factory to an object-store backend under the same protocol; HTTP contract stays stable.

## HTTP surface (all require `DAPP_API_KEY`)

Router: [`src/api/routes/skills.py`](../../../src/api/routes/skills.py), mounted in [`src/api/main.py`](../../../src/api/main.py).

| Method | Path | Purpose |
|--------|------|---------|
| `GET` | `/skills` | List `name` + `description` (frontmatter) |
| `GET` | `/skills/{name}` | JSON `{name, description, files}` |
| `GET` | `/skills/{name}/download` | Zip of the skill directory |
| `POST` | `/skills` | Upsert `{name, files: {"SKILL.md": "...", ...}}` |
| `DELETE` | `/skills/{name}` | Remove skill directory |

### Validation

- `name`: lowercase letters, digits, hyphens; ≤64; no leading/trailing hyphen
- `files` must include `SKILL.md`
- Frontmatter `name` must match path `{name}` when present
- Relative paths only; reject `..`, absolute paths, symlinks
- Caps: ≤20 files, ≤256 KiB/file, ≤1 MiB total

Errors: `400` validation, `404` missing, `503` store misconfigured / IO.

### Smoke

```bash
curl -H "X-API-Key: $DAPP_API_KEY" http://localhost:8000/skills
curl -H "X-API-Key: $DAPP_API_KEY" -X POST http://localhost:8000/skills \
  -H 'Content-Type: application/json' \
  -d '{"name":"demo-skill","files":{"SKILL.md":"---\nname: demo-skill\ndescription: Demo\n---\n\n# Demo\n"}}'
```

Related: [dapp-api-auth](../dapp-api-auth/SKILL.md), [dapp-data-plane](../dapp-data-plane/SKILL.md).
