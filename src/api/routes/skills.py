"""Authenticated /skills routes — file-based skill packages."""

from __future__ import annotations

import asyncio
from typing import Optional

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import Response
from pydantic import BaseModel, Field

from src.ai.skills.errors import (
    SkillNotFoundError,
    SkillValidationError,
    SkillsStoreError,
)
from src.ai.skills.factory import get_skills_store
from src.ai.skills.index import (
    delete_skill_embedding,
    reindex_skills,
    upsert_skill_embedding,
)
from src.ai.skills.search import search_skills

router = APIRouter()


class SkillSummaryResponse(BaseModel):
    name: str
    description: Optional[str] = Field(
        default=None, description="From SKILL.md frontmatter when present"
    )


class SkillPackageResponse(BaseModel):
    name: str
    description: Optional[str] = None
    files: dict[str, str] = Field(description="Relative path → UTF-8 file contents")


class SkillUpsertRequest(BaseModel):
    name: str = Field(
        ...,
        min_length=1,
        max_length=64,
        description="Skill directory name (slug)",
    )
    files: dict[str, str] = Field(
        ...,
        min_length=1,
        description="Must include SKILL.md; other relative paths allowed",
    )


class SkillDeleteResponse(BaseModel):
    status: str = "deleted"
    name: str


class SkillSearchHit(BaseModel):
    name: str
    description: Optional[str] = None
    score: float = Field(description="Cosine similarity score")


class SkillSearchResponse(BaseModel):
    status: str = "success"
    query: str
    results: list[SkillSearchHit]


class SkillReindexResponse(BaseModel):
    status: str = "success"
    indexed: int = 0
    removed: int = 0


def _store():
    return get_skills_store()


def _map_errors(exc: Exception) -> HTTPException:
    if isinstance(exc, SkillNotFoundError):
        return HTTPException(status_code=404, detail=str(exc))
    if isinstance(exc, SkillValidationError):
        return HTTPException(status_code=400, detail=str(exc))
    if isinstance(exc, SkillsStoreError):
        return HTTPException(status_code=503, detail=str(exc))
    raise exc


@router.get(
    "/search",
    response_model=SkillSearchResponse,
    summary="Semantic search skill packages",
)
async def search_skill_packages(
    query: str = Query(..., min_length=1, description="Natural-language skill query"),
    limit: int = Query(default=8, ge=1, le=50, description="Max hits (1–50)"),
) -> SkillSearchResponse:
    """Cosine search over ``embeddings.skills`` (name + description + SKILL.md).

    **Ownership:** AI (``hermes/{instance}/skills/``). **Auth:** API key.

    **When to use:** Find which skill package to load for a task. After bulk
    upserts call ``POST /skills/reindex`` if search looks stale. Not memory
    search (``GET /memory/search``).

    **Success:** ``{status, query, results}``. **Errors:** 401; 503 store down.
    """
    try:
        payload = await asyncio.to_thread(search_skills, query, limit)
    except SkillsStoreError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return SkillSearchResponse(**payload)


@router.post(
    "/reindex",
    response_model=SkillReindexResponse,
    summary="Rebuild skill search embeddings",
)
async def reindex_skill_embeddings() -> SkillReindexResponse:
    """Rebuild ``embeddings.skills`` from the current skills store.

    **Ownership:** AI. **Auth:** API key required.

    **When to use:** After external lake edits or when ``/skills/search`` misses
    packages that ``GET /skills`` lists. Single-skill upsert already refreshes
    that skill's embedding.

    **Success:** ``{status, indexed, removed}``. **Errors:** 401; 400/503 store.
    """
    try:
        payload = await asyncio.to_thread(reindex_skills, _store())
    except (SkillValidationError, SkillNotFoundError, SkillsStoreError) as exc:
        raise _map_errors(exc) from exc
    return SkillReindexResponse(**payload)


@router.get(
    "",
    response_model=list[SkillSummaryResponse],
    summary="List skill packages",
)
async def list_skills() -> list[SkillSummaryResponse]:
    """List skills (name + description from SKILL.md frontmatter).

    **Ownership:** AI. **Auth:** API key required.

    **When to use:** Inventory available packages before ``GET /skills/{name}``
    or download. For semantic discovery prefer ``GET /skills/search``.

    **Success:** array of summaries. **Errors:** 401; 503 store unavailable.
    """
    try:
        items = await asyncio.to_thread(_store().list)
    except (SkillValidationError, SkillNotFoundError, SkillsStoreError) as exc:
        raise _map_errors(exc) from exc
    return [SkillSummaryResponse(**item) for item in items]


@router.get(
    "/download",
    summary="Download all skills as zip",
)
async def download_all_skills(
    all: bool = Query(False, description="Must be true to download the full archive"),
) -> Response:
    """Download a zip of all skill packages when ``all=true``.

    **Ownership:** AI. **Auth:** API key required.

    **When to use:** Clone the skills plane (part of Hermes backup). Per-skill
    zip is ``GET /skills/{name}/download``. ``all`` must be ``true`` or the
    call returns 400 (avoids colliding with ``/{name}``).

    **Success:** ``application/zip`` attachment ``skills.zip``.
    **Errors:** 401; 400 if ``all`` is not true; 503 store unavailable.
    """
    if not all:
        raise HTTPException(
            status_code=400,
            detail=(
                "Per-skill download is /skills/{name}/download; "
                "pass all=true for the full archive"
            ),
        )
    try:
        data = await asyncio.to_thread(_store().zip_all_bytes)
    except (SkillValidationError, SkillNotFoundError, SkillsStoreError) as exc:
        raise _map_errors(exc) from exc
    return Response(
        content=data,
        media_type="application/zip",
        headers={"Content-Disposition": 'attachment; filename="skills.zip"'},
    )


@router.get(
    "/{name}",
    response_model=SkillPackageResponse,
    summary="Get one skill package",
)
async def get_skill(name: str) -> SkillPackageResponse:
    """Fetch one skill package as a files map.

    **Ownership:** AI. **Auth:** API key required.

    **When to use:** Load SKILL.md + supporting files into an agent context.
    For a zip artifact use ``GET /skills/{name}/download``.

    **Success:** ``{name, description?, files}``. **Errors:** 401; 404; 503.
    """
    try:
        package = await asyncio.to_thread(_store().get, name)
    except (SkillValidationError, SkillNotFoundError, SkillsStoreError) as exc:
        raise _map_errors(exc) from exc
    return SkillPackageResponse(**package)


@router.get(
    "/{name}/download",
    summary="Download one skill as zip",
)
async def download_skill(name: str) -> Response:
    """Download a zip of a single skill directory.

    **Ownership:** AI. **Auth:** API key required.

    **When to use:** Export one package. Full catalog zip is
    ``GET /skills/download?all=true``.

    **Success:** ``application/zip`` ``{name}.zip``. **Errors:** 401; 404; 503.
    """
    try:
        data = await asyncio.to_thread(_store().zip_bytes, name)
    except (SkillValidationError, SkillNotFoundError, SkillsStoreError) as exc:
        raise _map_errors(exc) from exc
    return Response(
        content=data,
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{name}.zip"'},
    )


@router.post(
    "",
    response_model=SkillPackageResponse,
    summary="Upsert a skill package",
)
async def upsert_skill(body: SkillUpsertRequest) -> SkillPackageResponse:
    """Upsert a skill package (JSON files map; must include ``SKILL.md``).

    **Ownership:** AI. **Auth:** API key required.

    **When to use:** Create or replace a skill on the lake (default
    ``SKILLS_BACKEND=s3``). Also upserts the search embedding for that skill.

    **Body:** ``name``, ``files`` map including ``SKILL.md``.

    **Success:** stored package. **Errors:** 401; 400 validation; 503 store.
    """
    try:
        package = await asyncio.to_thread(_store().put, body.name, body.files)
        await asyncio.to_thread(upsert_skill_embedding, package["name"], package["files"])
    except (SkillValidationError, SkillNotFoundError, SkillsStoreError) as exc:
        raise _map_errors(exc) from exc
    return SkillPackageResponse(**package)


@router.delete(
    "/{name}",
    response_model=SkillDeleteResponse,
    summary="Delete a skill package",
)
async def delete_skill(name: str) -> SkillDeleteResponse:
    """Remove a skill directory and its search index row.

    **Ownership:** AI. **Auth:** API key required.

    **When to use:** Drop an obsolete skill. Idempotent delete of the embedding
    row follows store delete.

    **Success:** ``{status: deleted, name}``. **Errors:** 401; 404; 503.
    """
    try:
        await asyncio.to_thread(_store().delete, name)
        await asyncio.to_thread(delete_skill_embedding, name)
    except (SkillValidationError, SkillNotFoundError, SkillsStoreError) as exc:
        raise _map_errors(exc) from exc
    return SkillDeleteResponse(name=name)
