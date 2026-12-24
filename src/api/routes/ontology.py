"""Authenticated /ontology routes — operator vocabulary, resolve, mappings."""

from __future__ import annotations

import asyncio
from typing import Any, Optional

from fastapi import APIRouter, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel, Field

from src.ai.ontology.errors import (
    OntologyConflictError,
    OntologyNotFoundError,
    OntologyStoreError,
    OntologyValidationError,
)
from src.ai.ontology.factory import get_ontology_store
from src.ai.ontology.parse import EXPORT_FORMATS
from src.ai.ontology.resolve import resolve_query

router = APIRouter()


class OntologyMeta(BaseModel):
    instance_id: str
    ontology_key: str
    filename: str
    size_bytes: int
    format: str
    extension: str
    description: Optional[str] = None
    uploaded_at: str


class OntologyListResponse(BaseModel):
    instance_id: str
    ontologies: list[OntologyMeta]


class OntologyDeleteResponse(BaseModel):
    status: str = "success"
    ontology_key: str
    instance_id: str


class MappingBody(BaseModel):
    table: str = Field(..., min_length=1, max_length=255)
    concept: str = Field(..., min_length=1, max_length=255)
    owner: Optional[str] = Field(default=None, max_length=255)
    authoritative: bool = False


class MappingListResponse(BaseModel):
    instance_id: str
    mappings: list[dict[str, Any]]


class ResolveResponse(BaseModel):
    query: str
    concepts: list[dict[str, Any]]
    mappings: list[dict[str, Any]]


def _store():
    return get_ontology_store()


def _map_errors(exc: Exception) -> HTTPException:
    if isinstance(exc, OntologyNotFoundError):
        return HTTPException(status_code=404, detail=str(exc))
    if isinstance(exc, OntologyConflictError):
        return HTTPException(status_code=409, detail=str(exc))
    if isinstance(exc, OntologyValidationError):
        return HTTPException(status_code=400, detail=str(exc))
    if isinstance(exc, OntologyStoreError):
        return HTTPException(status_code=503, detail=str(exc))
    raise exc


def _instance(instance_id: str | None) -> str:
    from src.ai.ontology.validation import validate_ontology_instance_id

    try:
        return validate_ontology_instance_id(instance_id)
    except OntologyValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post(
    "",
    response_model=OntologyMeta,
    summary="Upload an ontology vocabulary",
)
async def upload_ontology(
    ontology_key: str = Form(..., description="Unique key for this vocabulary"),
    ontology_file: UploadFile = File(..., description="RDF/OWL vocabulary file"),
    description: Optional[str] = Form(default=None),
    instance_id: Optional[str] = Form(default=None),
) -> OntologyMeta:
    """Store one RDF vocabulary on the Hermes ontology plane.

    **Ownership:** AI (``hermes/{instance}/ontology/``). **Auth:** API key.

    **When to use:** Load a shared model of what things mean before resolve,
    memory tagging, or lake-table mapping. Not lake landing (``/lake/objects``).

    **Success:** ontology metadata. **Errors:** 401; 400 parse/format;
    409 duplicate key; 503 lake unavailable.
    """
    body = await ontology_file.read()
    filename = ontology_file.filename or "ontology.ttl"
    try:
        meta = await asyncio.to_thread(
            _store().put_ontology,
            ontology_key,
            body,
            filename,
            description=description,
            instance_id=instance_id,
        )
    except (
        OntologyValidationError,
        OntologyConflictError,
        OntologyStoreError,
    ) as exc:
        raise _map_errors(exc) from exc
    return OntologyMeta(**meta)


@router.get(
    "",
    response_model=OntologyListResponse,
    summary="List uploaded ontologies",
)
async def list_ontologies(
    instance_id: Optional[str] = Query(default=None),
) -> OntologyListResponse:
    """List vocabularies for a Hermes instance.

    **Ownership:** AI. **Auth:** API key. Empty list when none uploaded.
    **Errors:** 401; 400 bad instance_id; 503 lake unavailable.
    """
    iid = _instance(instance_id)
    try:
        rows = await asyncio.to_thread(_store().list_ontologies, iid)
    except (OntologyValidationError, OntologyStoreError) as exc:
        raise _map_errors(exc) from exc
    return OntologyListResponse(
        instance_id=iid, ontologies=[OntologyMeta(**row) for row in rows]
    )


@router.get(
    "/resolve",
    response_model=ResolveResponse,
    summary="Ground a query in the ontology",
)
async def resolve_ontology_query(
    query: str = Query(..., min_length=1, description="Text to ground"),
    instance_id: Optional[str] = Query(default=None),
) -> ResolveResponse:
    """Resolve query words to canonical concepts and mapped lake tables.

    **Ownership:** AI. **Auth:** API key. No LLM call.

    Unmatched queries return empty ``concepts`` and ``mappings``.
    **Errors:** 401; 400 bad instance_id; 503 store unavailable.
    """
    try:
        payload = await asyncio.to_thread(resolve_query, query, instance_id)
    except (OntologyValidationError, OntologyStoreError) as exc:
        raise _map_errors(exc) from exc
    return ResolveResponse(**payload)


@router.get(
    "/mappings",
    response_model=MappingListResponse,
    summary="List lake-table ontology mappings",
)
async def list_mappings(
    instance_id: Optional[str] = Query(default=None),
) -> MappingListResponse:
    """List explicit table → concept mappings.

    **Ownership:** AI. **Auth:** API key. Mappings are operator-declared;
    DAPP does not scan warehouse tables in v1.
    """
    iid = _instance(instance_id)
    try:
        rows = await asyncio.to_thread(_store().list_mappings, iid)
    except (OntologyValidationError, OntologyStoreError) as exc:
        raise _map_errors(exc) from exc
    return MappingListResponse(instance_id=iid, mappings=rows)


@router.put(
    "/mappings",
    summary="Upsert a lake-table ontology mapping",
)
async def put_mapping(
    body: MappingBody,
    instance_id: Optional[str] = Query(default=None),
) -> dict[str, Any]:
    """Map a lake table to an ontology concept.

    **Ownership:** AI. **Auth:** API key. Optional ``owner`` and
    ``authoritative`` mark the system of record.
    """
    try:
        mapping = await asyncio.to_thread(
            _store().put_mapping, body.model_dump(), instance_id
        )
    except (OntologyValidationError, OntologyStoreError) as exc:
        raise _map_errors(exc) from exc
    return mapping


@router.delete(
    "/mappings/{table}",
    summary="Delete a lake-table ontology mapping",
)
async def delete_mapping(
    table: str,
    instance_id: Optional[str] = Query(default=None),
) -> dict[str, Any]:
    """Remove the mapping for one table name.

    **Ownership:** AI. **Auth:** API key.

    **When to use:** Drop a lake-table mapping that is stale or wrong.
    Mappings are operator-declared; DAPP does not scan warehouse tables.

    **Errors:** 401; 404 missing mapping; 503 lake unavailable.
    """
    iid = _instance(instance_id)
    try:
        await asyncio.to_thread(_store().delete_mapping, table, iid)
    except (
        OntologyValidationError,
        OntologyNotFoundError,
        OntologyStoreError,
    ) as exc:
        raise _map_errors(exc) from exc
    return {"status": "success", "table": table, "instance_id": iid}


@router.get(
    "/{ontology_key}",
    response_model=OntologyMeta,
    summary="Get ontology metadata",
)
async def get_ontology(
    ontology_key: str,
    instance_id: Optional[str] = Query(default=None),
) -> OntologyMeta:
    """Fetch metadata for one vocabulary.

    **Ownership:** AI. **Auth:** API key. **Errors:** 401; 404 missing.
    """
    try:
        meta = await asyncio.to_thread(
            _store().get_meta, ontology_key, instance_id
        )
    except (
        OntologyValidationError,
        OntologyNotFoundError,
        OntologyStoreError,
    ) as exc:
        raise _map_errors(exc) from exc
    return OntologyMeta(**meta)


@router.get(
    "/{ontology_key}/export",
    summary="Download an ontology vocabulary",
)
async def export_ontology(
    ontology_key: str,
    export_format: str = Query(
        default="turtle",
        alias="format",
        description="turtle (default), xml, json-ld, or nt",
    ),
    instance_id: Optional[str] = Query(default=None),
) -> Response:
    """Re-serialize a stored vocabulary. Default format is Turtle.

    **Ownership:** AI. **Auth:** API key. Pair with ``GET /ontology`` for clone.
    """
    if export_format not in EXPORT_FORMATS:
        raise HTTPException(
            status_code=400,
            detail="Unsupported format. Use one of: " + ", ".join(EXPORT_FORMATS),
        )
    try:
        payload, media_type, extension = await asyncio.to_thread(
            _store().export_ontology,
            ontology_key,
            export_format,
            instance_id,
        )
    except (
        OntologyValidationError,
        OntologyNotFoundError,
        OntologyStoreError,
    ) as exc:
        raise _map_errors(exc) from exc
    filename = f"{ontology_key}.{extension}"
    return Response(
        content=payload,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.delete(
    "/{ontology_key}",
    response_model=OntologyDeleteResponse,
    summary="Delete an ontology vocabulary",
)
async def delete_ontology(
    ontology_key: str,
    instance_id: Optional[str] = Query(default=None),
) -> OntologyDeleteResponse:
    """Remove one vocabulary. Mappings stay until deleted separately.

    **Ownership:** AI. **Auth:** API key. **Errors:** 401; 404 missing.
    """
    iid = _instance(instance_id)
    try:
        await asyncio.to_thread(_store().delete_ontology, ontology_key, iid)
    except (
        OntologyValidationError,
        OntologyNotFoundError,
        OntologyStoreError,
    ) as exc:
        raise _map_errors(exc) from exc
    return OntologyDeleteResponse(ontology_key=ontology_key, instance_id=iid)
