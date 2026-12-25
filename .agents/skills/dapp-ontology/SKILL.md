---
name: dapp-ontology
description: >-
  Use this skill when working on DAPP ontology: operator RDF/OWL vocabulary on
  the private lake (ONTOLOGY_BACKEND=lake|memory), authenticated /ontology HTTP
  (upload, list, export, delete, resolve, lake-table mappings), query grounding,
  or optional ontology_concepts on /memory ingest and search.
---

# DAPP Ontology

DAPP is the private brain for any AI. Ontology is the operator-owned vocabulary that any attached AI can resolve, tag memories with, and map lake tables to.

The operator uploads RDF/OWL. DAPP stores and serves that meaning. Extraction stays with the caller’s model. Spec: [`docs/ONTOLOGY.md`](../../../docs/ONTOLOGY.md).

**Shipped:** authenticated `/ontology/*` (OpenAPI **AI**), lake layout `hermes/{instance}/ontology/`, optional `ontology_concepts` on `/memory`, search `grounding`, explicit table mappings. **Annotate** is the default: unknown tags stay stored.

Ontology is optional. A missing vocabulary does not fail `/readyz`. Search still works with no ontology uploaded.

CoALA `taxonomy` (`episodic` | `semantic` | `procedural` | `sensory`) stays a separate shipped field. Hierarchical taxonomy (domains, topics, tags) stays **planned LATER**. DIKW Private Brain stays **planned NEXT**. Codice architecture ontology is a different product. DAPP does not vendor Cognee or copy Cognee source.

## Layout

```text
hermes/{instance}/ontology/{key}.ttl|.owl|.rdf|.xml|.n3|.jsonld|.nt
hermes/{instance}/ontology/{key}.meta.json
hermes/{instance}/ontology/mappings.json
```

Helpers: [`src/ai/hermes_layout.py`](../../../src/ai/hermes_layout.py). Callers never receive `LAKE_S3_*`.

| Variable | Role |
|----------|------|
| `ONTOLOGY_BACKEND` | Default `lake`. `memory` for unit tests. |
| `HERMES_INSTANCE_ID` | Path / instance scope (default `default`). Routes accept optional `instance_id`. |

Package: [`src/ai/ontology/`](../../../src/ai/ontology/). Router: [`src/api/routes/ontology.py`](../../../src/api/routes/ontology.py). Parse with pinned `rdflib`. JSON-LD `@context` must be inline.

## HTTP

Auth: `X-API-Key` or Bearer `DAPP_API_KEY`. See [dapp-api-auth](../dapp-api-auth/SKILL.md). `/ontology/resolve` and `/ontology/mappings` are registered before `/ontology/{key}`.

| Method | Path | Role |
|--------|------|------|
| `POST` | `/ontology` | Multipart upload: `ontology_key`, `ontology_file`, optional `description`, optional `instance_id` |
| `GET` | `/ontology` | List keys and metadata |
| `GET` | `/ontology/{key}` | Metadata |
| `GET` | `/ontology/{key}/export` | Download RDF (`format=turtle` default; `xml`, `json-ld`, `nt`) |
| `DELETE` | `/ontology/{key}` | Remove vocab; mappings stay |
| `GET` | `/ontology/resolve` | Ground `query` to concepts; include matching table maps |
| `GET` | `/ontology/mappings` | List table → concept maps |
| `PUT` | `/ontology/mappings` | Upsert `{table, concept, owner?, authoritative?}` |
| `DELETE` | `/ontology/mappings/{table}` | Remove one mapping |

Unmatched resolve returns empty `concepts` and `mappings`. Duplicate key → 409. Bad RDF / format / JSON-LD context → 400. Lake down → 503.

Matching: IRI local name and `rdfs:label`, compact case-insensitive keys. Query runs longest first. Singular of the last word is tried. No fuzzy match. No LLM. No embedding call.

## Memories

Optional ingest field `ontology_concepts` (max 20 strings). Stored as JSONB on `memories.agent_memories`. Additive column; existing rows survive. Annotate mode keeps unknown tags.

`GET /memory/search` keeps cosine ranking, adds top-level `grounding`, and accepts optional `concept=` (case-insensitive tag filter). `GET /memory/export` includes `ontology_concepts`. See [dapp-vector-memory](../dapp-vector-memory/SKILL.md).

## Clone / durability

Clone with `GET /ontology`, `GET /ontology/{key}/export`, and `GET /ontology/mappings`. Pair with `/memory/export`, `/state/export`, `/skills/download`, and `/config/soul`. Park archives on `POST|GET /backup`.

## Out of v1

LLM entity extraction, knowledge graph, SPARQL, OWL-RL, strict drop mode, catalog auto-discovery, Cognee runtime, Neo4j, MotherDuck ontology plane, Face ontology authoring UI. Knowledge Explorer may use memory concept tags as map types.

## Tests

Default pytest: `ONTOLOGY_BACKEND=memory` in [`tests/conftest.py`](../../../tests/conftest.py). Coverage: [`tests/test_ontology.py`](../../../tests/test_ontology.py).

## Related

- Spec: [`docs/ONTOLOGY.md`](../../../docs/ONTOLOGY.md)
- Lake zones: [dapp-private-lake](../dapp-private-lake/SKILL.md)
- Auth: [dapp-api-auth](../dapp-api-auth/SKILL.md)
- Memories: [dapp-vector-memory](../dapp-vector-memory/SKILL.md)
