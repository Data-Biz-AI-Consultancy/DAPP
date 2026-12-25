---
title: Ontology
---

# Ontology

Ontology is part of the [private brain](./private-brain.md). Upload a shared vocabulary. Any attached AI can resolve terms, tag memories, and map lake tables to the same concepts.

DAPP stores and serves that meaning. The caller’s model still does the extraction. Hermes is first-class for open-source and self-hosted users. Claude is also first-class. Other HTTP callers use the same `DAPP_API_KEY` contract.

CoALA `taxonomy` (`episodic`, `semantic`, `procedural`, `sensory`) stays the shipped cognitive type. Hierarchical taxonomy is planned later. DIKW Private Brain is planned NEXT. Ontology is classes, individuals, relationships, and IRIs.

Ontology is optional. Search still works with no vocabulary uploaded. A missing ontology does not fail `/readyz`.

## What you can do today

Upload an RDF/OWL file, resolve a query, tag memories, and declare lake-table mappings.

Callers use HTTP and `DAPP_API_KEY`. Lake credentials stay inside DAPP. Files live under `hermes/{instance}/ontology/`.

Shipped ontology routes:

| Method | Path | Role |
|--------|------|------|
| `POST` | `/ontology` | Upload one RDF file plus `ontology_key` |
| `GET` | `/ontology` | List keys and metadata |
| `GET` | `/ontology/{key}` | Metadata |
| `GET` | `/ontology/{key}/export` | Download RDF (`format=turtle` default) |
| `DELETE` | `/ontology/{key}` | Remove the vocabulary |
| `GET` | `/ontology/resolve` | Ground `query` to concepts; include mapped tables |
| `GET` | `/ontology/mappings` | List table → concept maps |
| `PUT` | `/ontology/mappings` | Upsert `{table, concept, owner?, authoritative?}` |
| `DELETE` | `/ontology/mappings/{table}` | Remove one mapping |

Accepted files: `.ttl`, `.owl`, `.rdf`, `.xml`, `.n3`, `.jsonld`, `.nt`. JSON-LD must carry its `@context` inline.

`GET /ontology/resolve?query=customers` returns matched concepts and any mappings whose concept matches. An unmatched query returns empty grounding.

Memories can carry optional `ontology_concepts`. Unknown tags stay stored. `GET /memory/search` still ranks by cosine, adds query `grounding`, and accepts optional `concept=` to filter tagged hits.

Default mode is annotate: unknown terms stay stored.

Clone with `GET /ontology`, export each key, and `GET /ontology/mappings`. Pair with `/memory/export`, `/state/export`, `/skills/download`, and `/config/soul`.

## Later

Remaining Face screens are NOW. DIKW Private Brain and lake artifacts are NEXT. Hierarchical taxonomy and MCP are LATER. Knowledge Explorer can show memory `ontology_concepts` as types. See the [roadmap](../roadmap.md).

## Related

- [Private brain](./private-brain.md)
- [DIKW](./dikw.md)
- [Private lake](./private-lake.md)
- [Getting started](../getting-started.md)
- [Roadmap](../roadmap.md)
