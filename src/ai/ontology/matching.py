"""Compact-key matching and query grounding over parsed RDF graphs."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from itertools import accumulate

from rdflib import OWL, RDF, RDFS, Graph, URIRef
from rdflib.term import Node

_TOKEN_RE = re.compile(r"[A-Za-z0-9]+")
_NON_ALNUM_RE = re.compile(r"[^a-z0-9]+")
_STOPWORDS = frozenset(
    {
        "a",
        "an",
        "the",
        "and",
        "or",
        "of",
        "to",
        "for",
        "in",
        "on",
        "at",
        "by",
        "is",
        "are",
        "was",
        "were",
        "be",
        "will",
        "may",
        "what",
        "which",
        "who",
        "whom",
        "whose",
        "how",
        "do",
        "does",
        "did",
    }
)


def compact(text: str) -> str:
    return _NON_ALNUM_RE.sub("", (text or "").strip().lower())


def tokens_of(query: str) -> list[str]:
    return _TOKEN_RE.findall(query or "")


def singular(token: str) -> str:
    text = (token or "").strip()
    if len(text) > 3 and text.lower().endswith("s") and not text.lower().endswith("ss"):
        return text[:-1]
    return text


def local_name(iri: str) -> str:
    text = str(iri or "")
    if "#" in text:
        return text.rsplit("#", 1)[-1]
    return text.rstrip("/").rsplit("/", 1)[-1]


@dataclass
class OntologyTerm:
    canonical_name: str
    kind: str
    iri: str
    parents: tuple[str, ...]
    ontology_key: str
    keys: frozenset[str] = field(default_factory=frozenset)


@dataclass
class GroundedConcept:
    term: str
    canonical_name: str
    kind: str
    iri: str
    parents: tuple[str, ...]
    ontology_key: str

    def as_dict(self) -> dict:
        return {
            "term": self.term,
            "canonical_name": self.canonical_name,
            "kind": self.kind,
            "iri": self.iri,
            "parents": list(self.parents),
            "ontology_key": self.ontology_key,
        }


def index_graph(graph: Graph, ontology_key: str) -> dict[str, OntologyTerm]:
    """Map compact keys to the first class/individual that owns them."""
    classes = _declared_classes(graph)
    individuals = _declared_individuals(graph, classes)
    index: dict[str, OntologyTerm] = {}
    for iri in sorted(classes, key=str):
        term = _term_for(graph, iri, "class", ontology_key, classes)
        _register(index, term)
    for iri in sorted(individuals, key=str):
        term = _term_for(graph, iri, "individual", ontology_key, classes)
        _register(index, term)
    return index


def merge_indexes(indexes: list[dict[str, OntologyTerm]]) -> dict[str, OntologyTerm]:
    merged: dict[str, OntologyTerm] = {}
    for index in indexes:
        for key, term in index.items():
            merged.setdefault(key, term)
    return merged


def ground_query(query: str | None, index: dict[str, OntologyTerm]) -> list[GroundedConcept]:
    if not query or not index:
        return []
    tokens = tokens_of(query)
    if not tokens:
        return []
    longest = max((len(key) for key in index), default=0)
    ends = [0, *accumulate(len(compact(token)) for token in tokens)]
    singular_lengths = [len(compact(singular(token))) for token in tokens]
    concepts: list[GroundedConcept] = []
    matched_iris: set[str] = set()
    used: set[int] = set()
    for size in range(min(len(tokens), longest or 1), 0, -1):
        for start in range(len(tokens) - size + 1):
            end = start + size
            positions = range(start, end)
            if used.intersection(positions):
                continue
            run = tokens[start:end]
            if size == 1 and run[0].lower() in _STOPWORDS:
                continue
            if ends[end - 1] - ends[start] + singular_lengths[end - 1] > longest:
                continue
            term = _lookup_run(run, index)
            if term is None or term.iri in matched_iris:
                continue
            used.update(positions)
            matched_iris.add(term.iri)
            concepts.append(
                GroundedConcept(
                    term=" ".join(run),
                    canonical_name=term.canonical_name,
                    kind=term.kind,
                    iri=term.iri,
                    parents=term.parents,
                    ontology_key=term.ontology_key,
                )
            )
    return concepts


def _lookup_run(run: list[str], index: dict[str, OntologyTerm]) -> OntologyTerm | None:
    joined = compact("".join(run))
    if joined in index:
        return index[joined]
    last = singular(run[-1])
    retry = compact("".join([*run[:-1], last]))
    if retry != joined and retry in index:
        return index[retry]
    return None


def _declared_classes(graph: Graph) -> set[URIRef]:
    found: set[URIRef] = set()
    for rdf_type in (OWL.Class, RDFS.Class):
        for subject in graph.subjects(RDF.type, rdf_type):
            if isinstance(subject, URIRef):
                found.add(subject)
    return found


def _declared_individuals(graph: Graph, classes: set[URIRef]) -> set[URIRef]:
    found: set[URIRef] = set()
    for iri in classes:
        for subject in graph.subjects(RDF.type, iri):
            if isinstance(subject, URIRef) and subject not in classes:
                found.add(subject)
    return found


def _term_for(
    graph: Graph,
    iri: URIRef,
    kind: str,
    ontology_key: str,
    classes: set[URIRef],
) -> OntologyTerm:
    label = _label_of(graph, iri)
    name = label or local_name(str(iri))
    keys = {compact(local_name(str(iri))), compact(name)}
    keys.discard("")
    return OntologyTerm(
        canonical_name=name,
        kind=kind,
        iri=str(iri),
        parents=_parents_of(graph, iri, classes),
        ontology_key=ontology_key,
        keys=frozenset(keys),
    )


def _register(index: dict[str, OntologyTerm], term: OntologyTerm) -> None:
    for key in term.keys:
        index.setdefault(key, term)


def _label_of(graph: Graph, iri: URIRef) -> str | None:
    for value in graph.objects(iri, RDFS.label):
        text = str(value).strip()
        if text:
            return text
    return None


def _parents_of(graph: Graph, iri: Node, classes: set[URIRef]) -> tuple[str, ...]:
    parents: list[str] = []
    seen: set[str] = {str(iri)}
    frontier: list[URIRef] = []
    if iri in classes:
        frontier.extend(_class_parents(graph, iri, classes))
    else:
        for obj in graph.objects(iri, RDF.type):
            if isinstance(obj, URIRef) and obj in classes:
                frontier.append(obj)
    while frontier:
        current = frontier.pop(0)
        key = str(current)
        if key in seen:
            continue
        seen.add(key)
        parents.append(_label_of(graph, current) or local_name(key))
        frontier.extend(_class_parents(graph, current, classes))
    return tuple(parents)


def _class_parents(
    graph: Graph, iri: URIRef, classes: set[URIRef]
) -> list[URIRef]:
    found: list[URIRef] = []
    for parent in graph.objects(iri, RDFS.subClassOf):
        if isinstance(parent, URIRef) and parent in classes:
            found.append(parent)
    return found
