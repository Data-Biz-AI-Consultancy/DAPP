"""Ontology parse, grounding, HTTP, and memory concept tags."""

from __future__ import annotations

from io import BytesIO

import pytest

from src.ai.memory.embeddings import EMBEDDING_DIM
from src.ai.ontology.errors import OntologyValidationError
from src.ai.ontology.factory import clear_ontology_store_cache, get_ontology_store
from src.ai.ontology.matching import compact, ground_query, index_graph
from src.ai.ontology.parse import parse_rdf, refuse_external_jsonld_context
from src.ai.ontology.resolve import resolve_query
from src.ai.ontology.validation import normalize_ontology_concepts

BIZ_TTL = b"""
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix biz: <http://example.org/biz#> .

biz:Party a owl:Class ;
    rdfs:label "Party" .

biz:Customer a owl:Class ;
    rdfs:subClassOf biz:Party ;
    rdfs:label "Customer" .

biz:Acme a biz:Customer ;
    rdfs:label "Acme" .
"""


@pytest.fixture
def ontology_store(monkeypatch):
    monkeypatch.setenv("ONTOLOGY_BACKEND", "memory")
    monkeypatch.delenv("HERMES_INSTANCE_ID", raising=False)
    clear_ontology_store_cache()
    yield get_ontology_store()
    clear_ontology_store_cache()


def test_parse_turtle_and_reject_empty():
    graph, rdf_format, extension = parse_rdf(BIZ_TTL, "biz.ttl")
    assert rdf_format == "turtle"
    assert extension == ".ttl"
    assert len(graph) > 0
    with pytest.raises(OntologyValidationError, match="unsupported"):
        parse_rdf(BIZ_TTL, "biz.txt")
    with pytest.raises(OntologyValidationError, match="no RDF triples"):
        parse_rdf(b"@prefix owl: <http://www.w3.org/2002/07/owl#> .\n", "empty.ttl")


def test_jsonld_refuses_external_context():
    with pytest.raises(OntologyValidationError, match="inline"):
        refuse_external_jsonld_context(
            b'{"@context": "https://schema.org", "@id": "http://example.org/x"}'
        )


def test_compact_and_query_grounding():
    graph, _, _ = parse_rdf(BIZ_TTL, "biz.ttl")
    index = index_graph(graph, "biz")
    assert compact("Credit Exposure") == compact("CreditExposure")
    hits = ground_query("what do we know about customers?", index)
    assert hits[0].canonical_name == "Customer"
    assert hits[0].kind == "class"
    assert "Party" in hits[0].parents
    individuals = ground_query("Acme", index)
    assert individuals[0].canonical_name == "Acme"
    assert individuals[0].kind == "individual"


def test_store_upload_resolve_and_mappings(ontology_store):
    meta = ontology_store.put_ontology("biz", BIZ_TTL, "biz.ttl", description="Biz")
    assert meta["ontology_key"] == "biz"
    listed = ontology_store.list_ontologies()
    assert listed[0]["ontology_key"] == "biz"
    with pytest.raises(Exception, match="already exists"):
        ontology_store.put_ontology("biz", BIZ_TTL, "biz.ttl")
    ontology_store.put_mapping(
        {
            "table": "warehouse.customers",
            "concept": "Customer",
            "owner": "sales-ops",
            "authoritative": True,
        }
    )
    payload = resolve_query("customers")
    assert payload["concepts"][0]["canonical_name"] == "Customer"
    assert payload["mappings"][0]["table"] == "warehouse.customers"
    body, media, ext = ontology_store.export_ontology("biz", "turtle")
    assert ext == "ttl"
    assert b"Customer" in body
    assert "turtle" in media
    ontology_store.delete_mapping("warehouse.customers")
    ontology_store.delete_ontology("biz")
    assert ontology_store.list_ontologies() == []


def test_normalize_ontology_concepts():
    assert normalize_ontology_concepts([" Customer ", "customer", "Acme"]) == [
        "Customer",
        "Acme",
    ]
    with pytest.raises(OntologyValidationError, match="at most"):
        normalize_ontology_concepts([f"c{i}" for i in range(21)])


def test_ontology_routes_require_auth(client, api_key, ontology_store):
    assert client.get("/ontology").status_code == 401
    assert client.get("/ontology/resolve", params={"query": "customers"}).status_code == 401
    assert client.get("/ontology/mappings").status_code == 401


def test_ontology_http_round_trip(client, auth_headers, ontology_store):
    response = client.post(
        "/ontology",
        headers=auth_headers,
        data={"ontology_key": "biz", "description": "Biz vocab"},
        files={"ontology_file": ("biz.ttl", BytesIO(BIZ_TTL), "text/turtle")},
    )
    assert response.status_code == 200, response.text
    assert response.json()["ontology_key"] == "biz"

    listed = client.get("/ontology", headers=auth_headers)
    assert listed.status_code == 200
    assert listed.json()["ontologies"][0]["ontology_key"] == "biz"

    dup = client.post(
        "/ontology",
        headers=auth_headers,
        data={"ontology_key": "biz"},
        files={"ontology_file": ("biz.ttl", BytesIO(BIZ_TTL), "text/turtle")},
    )
    assert dup.status_code == 409

    resolved = client.get(
        "/ontology/resolve",
        headers=auth_headers,
        params={"query": "customers"},
    )
    assert resolved.status_code == 200
    assert resolved.json()["concepts"][0]["canonical_name"] == "Customer"

    mapped = client.put(
        "/ontology/mappings",
        headers=auth_headers,
        json={
            "table": "warehouse.customers",
            "concept": "Customer",
            "owner": "sales-ops",
            "authoritative": True,
        },
    )
    assert mapped.status_code == 200
    resolved = client.get(
        "/ontology/resolve",
        headers=auth_headers,
        params={"query": "customers"},
    )
    assert resolved.json()["mappings"][0]["authoritative"] is True

    exported = client.get("/ontology/biz/export", headers=auth_headers)
    assert exported.status_code == 200
    assert b"Customer" in exported.content

    deleted = client.delete("/ontology/biz", headers=auth_headers)
    assert deleted.status_code == 200
    missing = client.get("/ontology/biz", headers=auth_headers)
    assert missing.status_code == 404


def test_memory_ingest_and_search_ontology_concepts(
    client, auth_headers, ontology_store, monkeypatch
):
    client.post(
        "/ontology",
        headers=auth_headers,
        data={"ontology_key": "biz"},
        files={"ontology_file": ("biz.ttl", BytesIO(BIZ_TTL), "text/turtle")},
    )
    vector = [0.0] * EMBEDDING_DIM
    vector[0] = 1.0
    monkeypatch.setattr(
        "src.ai.memory.ingest.encode_texts", lambda texts: [list(vector) for _ in texts]
    )
    monkeypatch.setattr(
        "src.ai.memory.search.encode_texts", lambda texts: [list(vector)]
    )
    ingest = client.post(
        "/memory/ingest",
        headers=auth_headers,
        json={
            "ingested_by": "ricc",
            "ingested_by_name": "Ricc the AI CTO",
            "items": [
                {
                    "title": "Acme account",
                    "content": "Acme is our largest customer",
                    "taxonomy": "semantic",
                    "ontology_concepts": ["Customer", "UnknownTerm"],
                }
            ],
        },
    )
    assert ingest.status_code == 200, ingest.text
    search = client.get(
        "/memory/search",
        headers=auth_headers,
        params={"query": "customers", "concept": "Customer"},
    )
    assert search.status_code == 200, search.text
    body = search.json()
    assert body["grounding"][0]["canonical_name"] == "Customer"
    assert body["results"][0]["ontology_concepts"] == ["Customer", "UnknownTerm"]
