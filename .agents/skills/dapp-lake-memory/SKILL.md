---
name: dapp-lake-memory
description: >-
  Use this skill when working on DAPP lake Hermes planes: durable /state KV,
  /config/soul, and park uploads. Live memories live on pgvector — see
  dapp-vector-memory.
---

# DAPP Lake Hermes (state + soul)

DAPP is the private brain for any AI. This runbook covers lake Hermes state and soul that the brain uses. Live memories stay on pgvector.

`/state` and `/config/soul` stay on the private lake under `hermes/{HERMES_INSTANCE_ID}/`.
Live `/memory` storage is centralized in pgvector
([dapp-vector-memory](../dapp-vector-memory/SKILL.md)).

## Layout

```text
hermes/{instance}/
  config/soul.json
  state/{namespace}/{key}.json
  skills/{name}/…                              # see dapp-skills
  skills/_embeddings/{name}.json               # skill search index
  ontology/{key}.*                             # RDF vocab; see dapp-ontology
  ontology/{key}.meta.json
  ontology/mappings.json
  backups/{ts}/…                               # POST /backup park-only
  memories/{ts}/…                              # legacy park kind=vectordb only
```

Helpers: [`src/ai/hermes_layout.py`](../../../src/ai/hermes_layout.py).

## State + soul

| Surface | Lake path | Backend env |
|---------|-----------|-------------|
| `/state/*` | `hermes/{id}/state/{ns}/{key}.json` | `STATE_KV_BACKEND=lake` (default) |
| `/config/soul` | `hermes/{id}/config/soul.json` | `CONFIG_SOUL_BACKEND=lake` (default) |

`/config/*` is OpenAPI tag **AI** with `/memory/*`, `/ontology/*`, `/skills/*`, and `/state/*`
(paths stay `/config`). Use `*=memory` for unit tests.

Ontology vocabulary lives on a sibling Hermes plane (`/ontology/*`, `hermes/{id}/ontology/`). See [dapp-ontology](../dapp-ontology/SKILL.md). It is not stored in `/state` or `/config/soul`.

## Durability

- Clone via per-plane exports (`/memory/export`, `/ontology` + export + mappings, `/state/export`, `/skills/download`,
  `/config/soul`); park archives on `/backup`.
- `/memory/export` dumps the pgvector memories plane.

**Planned NEXT:** DIKW Private Brain. Lake files and tables are Data; pgvector memories are Information; Knowledge is skills, ontology, and the knowledge graph. Soul stays identity on `/config/soul`; Wisdom is curated Knowledge. **Planned LATER:** hierarchical taxonomy (domains, topics, tags) for memories and artifacts — a separate organizer from the shipped CoALA `taxonomy` field on `/memory`. It is not implemented on `/state` or `/config/soul`.

## Related

- pgvector memories: [dapp-vector-memory](../dapp-vector-memory/SKILL.md)
- Ontology vocabulary: [dapp-ontology](../dapp-ontology/SKILL.md)
- Lake zones + park uploads: [dapp-private-lake](../dapp-private-lake/SKILL.md)
- Skills packages: [dapp-skills](../dapp-skills/SKILL.md)
- Auth: [dapp-api-auth](../dapp-api-auth/SKILL.md)
