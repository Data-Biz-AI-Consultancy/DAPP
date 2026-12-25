# Ontology

DAPP is the private brain for any AI. Open source. Runs on your machine.

This file is the repo source of truth for DAPP ontology v1. Public docs copy: [`website/docs/features/ontology.md`](../website/docs/features/ontology.md).

**Status:** shipped. Authenticated `/ontology/*` is live. This file remains the repo source of truth.

## Job

The operator uploads a shared vocabulary. Any attached AI can resolve terms, tag memories, and map lake tables to the same concepts. DAPP stores and serves that meaning. Extraction stays with the caller’s model.

Hermes is first-class for open-source and self-hosted users. Claude is also first-class. Other HTTP callers use the same `DAPP_API_KEY` contract.

## Three organizers

| Organizer | Role | Status |
|-----------|------|--------|
| CoALA `taxonomy` | Cognitive type: `episodic`, `semantic`, `procedural`, `sensory` | Shipped on `/memory` |
| Hierarchical taxonomy | Domains, topics, tags | Planned, later |
| DIKW | Data, Information, Knowledge, Wisdom refinement | Planned NEXT |
| Ontology | Classes, individuals, relationships, IRIs | This spec |

Codice architecture ontology is a different product. It models repos and systems. DAPP ontology models the operator’s domain.

`cognee_customized` is a research snapshot of Cognee. DAPP does not vendor Cognee, run a Cognee sidecar, or copy Cognee source.

## v1 scope

Ships with this spec’s implementation:

- RDF/OWL vocabulary files on the private lake, scoped by Hermes instance
- Authenticated `/ontology/*` HTTP
- Optional `ontology_concepts` on `/memory/ingest` (annotate: unknown tags stay stored)
- `/memory/search` cosine hits plus query grounding
- Explicit lake-table mappings with optional `authoritative` and `owner`

Out of v1:

- LLM entity extraction, knowledge graph, SPARQL, OWL-RL reasoning, strict drop mode
- DIKW Private Brain, hierarchical taxonomy, lake artifacts, MCP, remaining DAPP Face screens
- Auto-discovery of warehouse tables
- Cognee runtime, Neo4j, extra graph store

Ontology is optional. A missing vocabulary does not fail `/readyz`. Search still works with no ontology uploaded.

Default mode is annotate: unknown terms stay stored.

## Lake layout

Ontology is a Hermes brain citizen, same pattern as soul, state, and skills. Callers never receive `LAKE_S3_*`.

```text
hermes/{instance}/ontology/{key}.ttl|.owl|.rdf|.xml|.n3|.jsonld|.nt
hermes/{instance}/ontology/{key}.meta.json
hermes/{instance}/ontology/mappings.json
```

`ONTOLOGY_BACKEND=lake` (default) stores those objects. `ONTOLOGY_BACKEND=memory` is the in-process test store.

Helpers: [`src/ai/hermes_layout.py`](../src/ai/hermes_layout.py).

### Key rules

- `ontology_key`: `^[A-Za-z0-9][A-Za-z0-9_.-]{0,127}$`
- Duplicate key on the same instance → HTTP 409
- One RDF file per upload
- Upload size cap: 2 MiB
- Parse on upload. Invalid RDF → HTTP 400
- Optional `instance_id` query, same default as `/config/soul` (`HERMES_INSTANCE_ID` or `default`)

### Accepted RDF formats

Filename extension selects the parser:

| Extension | RDF syntax |
|-----------|------------|
| `.ttl` | Turtle |
| `.owl`, `.rdf`, `.xml` | RDF/XML |
| `.n3` | N3 |
| `.jsonld` | JSON-LD |
| `.nt` | N-Triples |

JSON-LD must carry its `@context` inline. A URL, relative path, or `file:` `@context` is refused. DAPP does not fetch external contexts.

## HTTP contract

OpenAPI tag: **AI**. Auth: `X-API-Key` or `Authorization: Bearer` with `DAPP_API_KEY`. Same as `/memory`.

| Method | Path | Role |
|--------|------|------|
| `POST` | `/ontology` | Upload one RDF file + `ontology_key` |
| `GET` | `/ontology` | List keys and metadata |
| `GET` | `/ontology/{key}` | Metadata |
| `GET` | `/ontology/{key}/export` | Download RDF (`format=turtle` default) |
| `DELETE` | `/ontology/{key}` | Remove vocab |
| `GET` | `/ontology/resolve` | Ground `query` to concepts; include mapped tables |
| `GET` | `/ontology/mappings` | List table → concept maps |
| `PUT` | `/ontology/mappings` | Upsert `{table, concept, owner?, authoritative?}` |
| `DELETE` | `/ontology/mappings/{table}` | Remove one mapping |

`/ontology/resolve` and `/ontology/mappings` are registered before `/ontology/{key}`.

Optional `instance_id` on every ontology route.

### Upload

`POST /ontology` is multipart:

- `ontology_key` (required)
- `ontology_file` (required, one file)
- `description` (optional)
- `instance_id` (optional)

Success: `{ontology_key, filename, size_bytes, uploaded_at, description, instance_id}`.

Errors: 401; 400 bad key, format, parse, or JSON-LD context; 409 duplicate key; 503 lake unavailable.

### List / metadata / export / delete

`GET /ontology` returns `{ontologies: [...], instance_id}`.

`GET /ontology/{key}` returns metadata. 404 if missing.

`GET /ontology/{key}/export?format=turtle|xml|json-ld|nt` re-serializes the stored graph. Default `turtle`.

`DELETE /ontology/{key}` removes the vocab file and metadata. Mappings stay until deleted separately.

### Resolve

`GET /ontology/resolve?query=customers`

Success:

```json
{
  "query": "customers",
  "concepts": [
    {
      "term": "customers",
      "canonical_name": "Customer",
      "kind": "class",
      "iri": "http://example.org/biz#Customer",
      "parents": ["Party"],
      "ontology_key": "biz"
    }
  ],
  "mappings": [
    {
      "table": "warehouse.customers",
      "concept": "Customer",
      "owner": "sales-ops",
      "authoritative": true
    }
  ]
}
```

Unmatched query returns empty `concepts` and `mappings`, not an error. No LLM call. No embedding call.

Mappings whose `concept` matches a grounded canonical name are included.

### Mappings

`PUT /ontology/mappings` body:

```json
{
  "table": "warehouse.customers",
  "concept": "Customer",
  "owner": "sales-ops",
  "authoritative": true
}
```

`table` and `concept` are required. `owner` is optional. `authoritative` defaults to `false`. Upsert replaces the row for that table.

Mappings are explicit. DAPP does not scan warehouse tables in v1.

## Matching rules

Grounding reads classes and individuals from the uploaded graphs:

- Classes: `rdf:type owl:Class` or `rdf:type rdfs:Class`
- Individuals: typed by a declared class
- Parents: `rdfs:subClassOf`
- Labels: IRI local name (fragment after `#`, or last path segment) and `rdfs:label`

Compact key: lowercase, drop non-alphanumeric characters. `Credit Exposure`, `CreditExposure`, and `credit_exposure` share one key.

Query grounding tokenizes the query, then looks up word runs longest first. A matched run consumes its words. Singular of the last word is also tried (`customers` → `customer`). A lone English stopword is skipped.

No fuzzy matching in v1.

## Memories

Optional ingest field: `ontology_concepts` — a list of strings (max 20, each max 255). Stored as JSONB on `memories.agent_memories`. Additive column; existing rows survive.

Annotate mode: ingest stores caller tags even if the vocab does not know them.

`GET /memory/search` keeps cosine ranking. Optional `concept=` filters hits whose `ontology_concepts` contain that tag (case-insensitive). Response adds top-level `grounding` from the same resolver as `/ontology/resolve`. Each hit includes `ontology_concepts`.

`GET /memory/export` includes `ontology_concepts`.

Required CoALA `taxonomy` stays unchanged.

## Clone / export

Clone ontology with `GET /ontology` plus `GET /ontology/{key}/export`, and `GET /ontology/mappings`. Pair with `/memory/export`, `/state/export`, `/skills/download`, and `/config/soul`. Park archives on `POST|GET /backup`.

## Non-goals

- Cognee as a DAPP dependency
- Codice architecture ontology inside DAPP
- Shared lake or database credentials with callers
- Ontology authoring UI (remaining Face screens are NOW and are not live; Knowledge Explorer reads memory tags)
- Changing `/readyz` to require an ontology
