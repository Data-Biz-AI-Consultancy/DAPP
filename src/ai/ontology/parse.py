"""Parse and re-serialize operator RDF vocabularies."""

from __future__ import annotations

import json
from io import BytesIO
from pathlib import Path
from typing import Any

from rdflib import Graph

from src.ai.ontology.errors import OntologyValidationError

FORMAT_BY_EXT: dict[str, str] = {
    ".ttl": "turtle",
    ".owl": "xml",
    ".rdf": "xml",
    ".xml": "xml",
    ".n3": "n3",
    ".jsonld": "json-ld",
    ".nt": "nt",
}

EXPORT_FORMATS: dict[str, tuple[str, str, str]] = {
    "turtle": ("turtle", "text/turtle", "ttl"),
    "xml": ("xml", "application/rdf+xml", "rdf"),
    "json-ld": ("json-ld", "application/ld+json", "jsonld"),
    "nt": ("nt", "application/n-triples", "nt"),
}

CONTENT_TYPE_BY_FORMAT: dict[str, str] = {
    "turtle": "text/turtle",
    "xml": "application/rdf+xml",
    "n3": "text/n3",
    "json-ld": "application/ld+json",
    "nt": "application/n-triples",
}


def extension_of(filename: str | None) -> str:
    name = Path(str(filename or "")).name
    suffix = Path(name).suffix.lower()
    if suffix not in FORMAT_BY_EXT:
        allowed = ", ".join(sorted(FORMAT_BY_EXT))
        raise OntologyValidationError(
            f"unsupported ontology format. Use one of: {allowed}"
        )
    return suffix


def format_of(filename: str | None) -> str:
    return FORMAT_BY_EXT[extension_of(filename)]


def refuse_external_jsonld_context(body: bytes) -> None:
    """Reject JSON-LD whose @context would fetch a remote or file document."""
    try:
        payload = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise OntologyValidationError("JSON-LD ontology is not valid JSON") from exc
    _walk_jsonld_context(payload)


def _walk_jsonld_context(node: Any) -> None:
    if isinstance(node, list):
        for item in node:
            _walk_jsonld_context(item)
        return
    if not isinstance(node, dict):
        return
    context = node.get("@context")
    if context is not None:
        _assert_inline_context(context)
    for key, value in node.items():
        if key == "@context":
            continue
        _walk_jsonld_context(value)


def _assert_inline_context(context: Any) -> None:
    if isinstance(context, str):
        _refuse_context_ref(context)
        return
    if isinstance(context, list):
        for item in context:
            _assert_inline_context(item)
        return
    if isinstance(context, dict):
        return
    raise OntologyValidationError("JSON-LD @context must be inline")


def _refuse_context_ref(value: str) -> None:
    text = value.strip()
    if not text:
        return
    raise OntologyValidationError(
        "JSON-LD @context must be inline; external contexts are refused"
    )


def parse_rdf(body: bytes, filename: str | None) -> tuple[Graph, str, str]:
    """Return ``(graph, rdf_format, extension)`` or raise validation error."""
    extension = extension_of(filename)
    rdf_format = FORMAT_BY_EXT[extension]
    if rdf_format == "json-ld":
        refuse_external_jsonld_context(body)
    graph = Graph()
    try:
        graph.parse(data=body, format=rdf_format)
    except Exception as exc:
        raise OntologyValidationError("ontology file could not be parsed as RDF") from exc
    if len(graph) == 0:
        raise OntologyValidationError("ontology file contains no RDF triples")
    return graph, rdf_format, extension


def serialize_graph(graph: Graph, export_format: str) -> tuple[bytes, str, str]:
    chosen = (export_format or "turtle").strip().lower() or "turtle"
    if chosen not in EXPORT_FORMATS:
        allowed = ", ".join(EXPORT_FORMATS)
        raise OntologyValidationError(
            f"unsupported export format. Use one of: {allowed}"
        )
    rdf_format, media_type, extension = EXPORT_FORMATS[chosen]
    try:
        payload = graph.serialize(format=rdf_format)
    except Exception as exc:
        raise OntologyValidationError(
            f"ontology cannot be exported as {chosen}"
        ) from exc
    if isinstance(payload, str):
        body = payload.encode("utf-8")
    else:
        body = bytes(payload)
    return body, media_type, extension


def graph_from_bytes(body: bytes, rdf_format: str) -> Graph:
    graph = Graph()
    graph.parse(data=BytesIO(body), format=rdf_format)
    return graph
