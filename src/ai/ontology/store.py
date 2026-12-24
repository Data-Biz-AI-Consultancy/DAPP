"""Ontology vocab and mapping stores — lake by default, in-memory for tests."""

from __future__ import annotations

import json
import logging
import threading
from datetime import datetime, timezone
from typing import Any, Protocol

from rdflib import Graph

from src.ai.hermes_layout import (
    ontology_file_key,
    ontology_mappings_key,
    ontology_meta_key,
    ontology_prefix,
)
from src.ai.ontology.errors import (
    OntologyConflictError,
    OntologyNotFoundError,
    OntologyStoreError,
    OntologyValidationError,
)
from src.ai.ontology.matching import OntologyTerm, index_graph, merge_indexes
from src.ai.ontology.parse import (
    CONTENT_TYPE_BY_FORMAT,
    graph_from_bytes,
    parse_rdf,
    serialize_graph,
)
from src.ai.ontology.validation import (
    validate_description,
    validate_mapping_payload,
    validate_ontology_instance_id,
    validate_ontology_key,
    validate_upload_bytes,
)
from src.utils import lake_s3

logger = logging.getLogger("dapp.ontology")


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _iso(value: datetime | str | None) -> str:
    if isinstance(value, datetime):
        return value.isoformat()
    if value:
        return str(value)
    return _utcnow().isoformat()


class OntologyStore(Protocol):
    def list_ontologies(self, instance_id: str | None = None) -> list[dict[str, Any]]: ...

    def get_meta(
        self, ontology_key: str, instance_id: str | None = None
    ) -> dict[str, Any]: ...

    def put_ontology(
        self,
        ontology_key: str,
        body: bytes,
        filename: str,
        *,
        description: str | None = None,
        instance_id: str | None = None,
    ) -> dict[str, Any]: ...

    def export_ontology(
        self,
        ontology_key: str,
        export_format: str = "turtle",
        instance_id: str | None = None,
    ) -> tuple[bytes, str, str]: ...

    def delete_ontology(
        self, ontology_key: str, instance_id: str | None = None
    ) -> None: ...

    def list_mappings(self, instance_id: str | None = None) -> list[dict[str, Any]]: ...

    def put_mapping(
        self, payload: dict[str, Any], instance_id: str | None = None
    ) -> dict[str, Any]: ...

    def delete_mapping(
        self, table: str, instance_id: str | None = None
    ) -> None: ...

    def load_index(
        self, instance_id: str | None = None
    ) -> dict[str, OntologyTerm]: ...


def _meta_entry(
    *,
    instance_id: str,
    ontology_key: str,
    filename: str,
    size_bytes: int,
    rdf_format: str,
    extension: str,
    description: str | None,
    uploaded_at: datetime,
) -> dict[str, Any]:
    return {
        "instance_id": instance_id,
        "ontology_key": ontology_key,
        "filename": filename,
        "size_bytes": size_bytes,
        "format": rdf_format,
        "extension": extension.lstrip("."),
        "description": description,
        "uploaded_at": uploaded_at.isoformat(),
    }


class InMemoryOntologyStore:
    """Process-local ontology store for unit / API tests."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._ontologies: dict[str, dict[str, dict[str, Any]]] = {}
        self._mappings: dict[str, dict[str, dict[str, Any]]] = {}

    def list_ontologies(self, instance_id: str | None = None) -> list[dict[str, Any]]:
        iid = validate_ontology_instance_id(instance_id)
        with self._lock:
            rows = [dict(item["meta"]) for item in self._ontologies.get(iid, {}).values()]
        rows.sort(key=lambda item: str(item.get("ontology_key") or ""))
        return rows

    def get_meta(
        self, ontology_key: str, instance_id: str | None = None
    ) -> dict[str, Any]:
        iid = validate_ontology_instance_id(instance_id)
        key = validate_ontology_key(ontology_key)
        with self._lock:
            entry = self._ontologies.get(iid, {}).get(key)
            if entry is None:
                raise OntologyNotFoundError(f"ontology not found: {key}")
            return dict(entry["meta"])

    def put_ontology(
        self,
        ontology_key: str,
        body: bytes,
        filename: str,
        *,
        description: str | None = None,
        instance_id: str | None = None,
    ) -> dict[str, Any]:
        iid = validate_ontology_instance_id(instance_id)
        key = validate_ontology_key(ontology_key)
        payload = validate_upload_bytes(body)
        desc = validate_description(description)
        graph, rdf_format, extension = parse_rdf(payload, filename)
        now = _utcnow()
        meta = _meta_entry(
            instance_id=iid,
            ontology_key=key,
            filename=filename,
            size_bytes=len(payload),
            rdf_format=rdf_format,
            extension=extension,
            description=desc,
            uploaded_at=now,
        )
        with self._lock:
            bucket = self._ontologies.setdefault(iid, {})
            if key in bucket:
                raise OntologyConflictError(f"ontology key already exists: {key}")
            bucket[key] = {"meta": meta, "body": payload, "graph": graph}
        return dict(meta)

    def export_ontology(
        self,
        ontology_key: str,
        export_format: str = "turtle",
        instance_id: str | None = None,
    ) -> tuple[bytes, str, str]:
        iid = validate_ontology_instance_id(instance_id)
        key = validate_ontology_key(ontology_key)
        with self._lock:
            entry = self._ontologies.get(iid, {}).get(key)
            if entry is None:
                raise OntologyNotFoundError(f"ontology not found: {key}")
            graph: Graph = entry["graph"]
        return serialize_graph(graph, export_format)

    def delete_ontology(
        self, ontology_key: str, instance_id: str | None = None
    ) -> None:
        iid = validate_ontology_instance_id(instance_id)
        key = validate_ontology_key(ontology_key)
        with self._lock:
            bucket = self._ontologies.get(iid, {})
            if key not in bucket:
                raise OntologyNotFoundError(f"ontology not found: {key}")
            del bucket[key]

    def list_mappings(self, instance_id: str | None = None) -> list[dict[str, Any]]:
        iid = validate_ontology_instance_id(instance_id)
        with self._lock:
            rows = [dict(item) for item in self._mappings.get(iid, {}).values()]
        rows.sort(key=lambda item: str(item.get("table") or ""))
        return rows

    def put_mapping(
        self, payload: dict[str, Any], instance_id: str | None = None
    ) -> dict[str, Any]:
        iid = validate_ontology_instance_id(instance_id)
        mapping = validate_mapping_payload(payload)
        with self._lock:
            self._mappings.setdefault(iid, {})[mapping["table"]] = mapping
        return dict(mapping)

    def delete_mapping(self, table: str, instance_id: str | None = None) -> None:
        iid = validate_ontology_instance_id(instance_id)
        name = str(table or "").strip()
        if not name:
            raise OntologyValidationError("table is required")
        with self._lock:
            bucket = self._mappings.get(iid, {})
            if name not in bucket:
                raise OntologyNotFoundError(f"mapping not found: {name}")
            del bucket[name]

    def load_index(self, instance_id: str | None = None) -> dict[str, OntologyTerm]:
        iid = validate_ontology_instance_id(instance_id)
        with self._lock:
            items = list(self._ontologies.get(iid, {}).items())
        indexes = [
            index_graph(entry["graph"], key) for key, entry in sorted(items)
        ]
        return merge_indexes(indexes)


class LakeOntologyStore:
    """Lake-backed ontology at ``hermes/{instance}/ontology/``."""

    def list_ontologies(self, instance_id: str | None = None) -> list[dict[str, Any]]:
        iid = validate_ontology_instance_id(instance_id)
        keys = _list_prefix(ontology_prefix(iid))
        rows: list[dict[str, Any]] = []
        for key in keys:
            if not key.endswith(".meta.json"):
                continue
            rows.append(_read_json(key))
        rows.sort(key=lambda item: str(item.get("ontology_key") or ""))
        return rows

    def get_meta(
        self, ontology_key: str, instance_id: str | None = None
    ) -> dict[str, Any]:
        iid = validate_ontology_instance_id(instance_id)
        key = validate_ontology_key(ontology_key)
        try:
            return _read_json(ontology_meta_key(key, iid))
        except lake_s3.LakeObjectNotFoundError as exc:
            raise OntologyNotFoundError(f"ontology not found: {key}") from exc

    def put_ontology(
        self,
        ontology_key: str,
        body: bytes,
        filename: str,
        *,
        description: str | None = None,
        instance_id: str | None = None,
    ) -> dict[str, Any]:
        iid = validate_ontology_instance_id(instance_id)
        key = validate_ontology_key(ontology_key)
        payload = validate_upload_bytes(body)
        desc = validate_description(description)
        _graph, rdf_format, extension = parse_rdf(payload, filename)
        _require_lake()
        meta_key = ontology_meta_key(key, iid)
        if lake_s3.head_key(meta_key) is not None:
            raise OntologyConflictError(f"ontology key already exists: {key}")
        now = _utcnow()
        meta = _meta_entry(
            instance_id=iid,
            ontology_key=key,
            filename=filename,
            size_bytes=len(payload),
            rdf_format=rdf_format,
            extension=extension,
            description=desc,
            uploaded_at=now,
        )
        file_key = ontology_file_key(key, extension, iid)
        try:
            lake_s3.put_bytes(
                file_key,
                payload,
                content_type=CONTENT_TYPE_BY_FORMAT.get(
                    rdf_format, "application/octet-stream"
                ),
            )
            lake_s3.put_bytes(
                meta_key,
                json.dumps(meta, ensure_ascii=False).encode("utf-8"),
                content_type="application/json",
            )
        except (lake_s3.LakeNotConfiguredError,) as exc:
            raise OntologyStoreError(str(exc)) from exc
        except Exception as exc:
            logger.warning("ontology put failed: %s", type(exc).__name__)
            raise OntologyStoreError("Ontology put failed") from exc
        return dict(meta)

    def export_ontology(
        self,
        ontology_key: str,
        export_format: str = "turtle",
        instance_id: str | None = None,
    ) -> tuple[bytes, str, str]:
        meta = self.get_meta(ontology_key, instance_id)
        iid = validate_ontology_instance_id(instance_id)
        key = validate_ontology_key(ontology_key)
        file_key = ontology_file_key(key, str(meta.get("extension") or "ttl"), iid)
        try:
            body, _ = lake_s3.get_bytes(file_key)
        except lake_s3.LakeObjectNotFoundError as exc:
            raise OntologyNotFoundError(f"ontology not found: {key}") from exc
        except lake_s3.LakeNotConfiguredError as exc:
            raise OntologyStoreError(str(exc)) from exc
        graph = graph_from_bytes(body, str(meta.get("format") or "turtle"))
        return serialize_graph(graph, export_format)

    def delete_ontology(
        self, ontology_key: str, instance_id: str | None = None
    ) -> None:
        meta = self.get_meta(ontology_key, instance_id)
        iid = validate_ontology_instance_id(instance_id)
        key = validate_ontology_key(ontology_key)
        try:
            lake_s3.delete_key(
                ontology_file_key(key, str(meta.get("extension") or "ttl"), iid)
            )
            lake_s3.delete_key(ontology_meta_key(key, iid))
        except lake_s3.LakeNotConfiguredError as exc:
            raise OntologyStoreError(str(exc)) from exc
        except Exception as exc:
            logger.warning("ontology delete failed: %s", type(exc).__name__)
            raise OntologyStoreError("Ontology delete failed") from exc

    def list_mappings(self, instance_id: str | None = None) -> list[dict[str, Any]]:
        iid = validate_ontology_instance_id(instance_id)
        data = _read_mappings(iid)
        rows = [dict(item) for item in data.values()]
        rows.sort(key=lambda item: str(item.get("table") or ""))
        return rows

    def put_mapping(
        self, payload: dict[str, Any], instance_id: str | None = None
    ) -> dict[str, Any]:
        iid = validate_ontology_instance_id(instance_id)
        mapping = validate_mapping_payload(payload)
        data = _read_mappings(iid)
        data[mapping["table"]] = mapping
        _write_mappings(iid, data)
        return dict(mapping)

    def delete_mapping(self, table: str, instance_id: str | None = None) -> None:
        iid = validate_ontology_instance_id(instance_id)
        name = str(table or "").strip()
        if not name:
            raise OntologyValidationError("table is required")
        data = _read_mappings(iid)
        if name not in data:
            raise OntologyNotFoundError(f"mapping not found: {name}")
        del data[name]
        _write_mappings(iid, data)

    def load_index(self, instance_id: str | None = None) -> dict[str, OntologyTerm]:
        iid = validate_ontology_instance_id(instance_id)
        indexes = []
        for meta in self.list_ontologies(iid):
            key = str(meta.get("ontology_key") or "")
            file_key = ontology_file_key(
                key, str(meta.get("extension") or "ttl"), iid
            )
            try:
                body, _ = lake_s3.get_bytes(file_key)
                graph = graph_from_bytes(body, str(meta.get("format") or "turtle"))
            except Exception as exc:
                logger.warning("ontology index load failed: %s", type(exc).__name__)
                raise OntologyStoreError("Ontology index load failed") from exc
            indexes.append(index_graph(graph, key))
        return merge_indexes(indexes)


def _require_lake() -> None:
    if not lake_s3.lake_configured():
        raise OntologyStoreError("Private lake S3 is not configured for ontology store")


def _list_prefix(prefix: str) -> list[str]:
    _require_lake()
    keys: list[str] = []
    token = None
    try:
        while True:
            page = lake_s3.list_keys(prefix, continuation_token=token)
            keys.extend(str(item["key"]) for item in page.get("objects") or [])
            if not page.get("is_truncated"):
                break
            token = page.get("next_continuation_token")
            if not token:
                break
    except lake_s3.LakeNotConfiguredError as exc:
        raise OntologyStoreError(str(exc)) from exc
    except Exception as exc:
        logger.warning("ontology list failed: %s", type(exc).__name__)
        raise OntologyStoreError("Ontology list failed") from exc
    return keys


def _read_json(key: str) -> dict[str, Any]:
    _require_lake()
    try:
        raw, _ = lake_s3.get_bytes(key)
    except lake_s3.LakeObjectNotFoundError:
        raise
    except lake_s3.LakeNotConfiguredError as exc:
        raise OntologyStoreError(str(exc)) from exc
    except Exception as exc:
        logger.warning("ontology read failed: %s", type(exc).__name__)
        raise OntologyStoreError("Ontology read failed") from exc
    try:
        data = json.loads(raw.decode("utf-8"))
    except json.JSONDecodeError as exc:
        raise OntologyStoreError("Ontology metadata is not valid JSON") from exc
    if not isinstance(data, dict):
        raise OntologyStoreError("Ontology metadata must be a JSON object")
    return data


def _read_mappings(instance_id: str) -> dict[str, dict[str, Any]]:
    key = ontology_mappings_key(instance_id)
    try:
        data = _read_json(key)
    except lake_s3.LakeObjectNotFoundError:
        return {}
    rows = data.get("mappings") if isinstance(data, dict) else None
    if not isinstance(rows, list):
        return {}
    out: dict[str, dict[str, Any]] = {}
    for item in rows:
        if isinstance(item, dict) and item.get("table"):
            out[str(item["table"])] = dict(item)
    return out


def _write_mappings(instance_id: str, data: dict[str, dict[str, Any]]) -> None:
    _require_lake()
    payload = {
        "instance_id": instance_id,
        "updated_at": _iso(_utcnow()),
        "mappings": [data[key] for key in sorted(data)],
    }
    try:
        lake_s3.put_bytes(
            ontology_mappings_key(instance_id),
            json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            content_type="application/json",
        )
    except lake_s3.LakeNotConfiguredError as exc:
        raise OntologyStoreError(str(exc)) from exc
    except Exception as exc:
        logger.warning("ontology mapping write failed: %s", type(exc).__name__)
        raise OntologyStoreError("Ontology mapping write failed") from exc
