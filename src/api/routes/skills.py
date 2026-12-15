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
    description: Optional[str] = None


class SkillPackageResponse(BaseModel):
    name: str
    description: Optional[str] = None
    files: dict[str, str]


class SkillUpsertRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=64)
    files: dict[str, str] = Field(..., min_length=1)


class SkillDeleteResponse(BaseModel):
    status: str = "deleted"
    name: str


class SkillSearchHit(BaseModel):
    name: str
    description: Optional[str] = None
    score: float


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


@router.get("/search", response_model=SkillSearchResponse)
async def search_skill_packages(
    query: str = Query(..., min_length=1, description="Natural-language skill query"),
    limit: int = Query(default=8, ge=1, le=50),
) -> SkillSearchResponse:
    """Cosine search over embeddings.skills (name + description + SKILL.md)."""
    try:
        payload = await asyncio.to_thread(search_skills, query, limit)
    except SkillsStoreError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return SkillSearchResponse(**payload)


@router.post("/reindex", response_model=SkillReindexResponse)
async def reindex_skill_embeddings() -> SkillReindexResponse:
    """Rebuild embeddings.skills from the current skills store."""
    try:
        payload = await asyncio.to_thread(reindex_skills, _store())
    except (SkillValidationError, SkillNotFoundError, SkillsStoreError) as exc:
        raise _map_errors(exc) from exc
    return SkillReindexResponse(**payload)


@router.get("", response_model=list[SkillSummaryResponse])
async def list_skills() -> list[SkillSummaryResponse]:
    """List skills (name + description from SKILL.md frontmatter)."""
    try:
        items = await asyncio.to_thread(_store().list)
    except (SkillValidationError, SkillNotFoundError, SkillsStoreError) as exc:
        raise _map_errors(exc) from exc
    return [SkillSummaryResponse(**item) for item in items]


@router.get("/download")
async def download_all_skills(
    all: bool = Query(False, description="Must be true to download the full archive"),
) -> Response:
    """Download a zip of all skill packages when ``all=true``.

    Registered before ``/{name}`` so ``/skills/download`` is not captured as a name.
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


@router.get("/{name}", response_model=SkillPackageResponse)
async def get_skill(name: str) -> SkillPackageResponse:
    """Fetch one skill package as a files map."""
    try:
        package = await asyncio.to_thread(_store().get, name)
    except (SkillValidationError, SkillNotFoundError, SkillsStoreError) as exc:
        raise _map_errors(exc) from exc
    return SkillPackageResponse(**package)


@router.get("/{name}/download")
async def download_skill(name: str) -> Response:
    """Download a zip of the skill directory."""
    try:
        data = await asyncio.to_thread(_store().zip_bytes, name)
    except (SkillValidationError, SkillNotFoundError, SkillsStoreError) as exc:
        raise _map_errors(exc) from exc
    return Response(
        content=data,
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{name}.zip"'},
    )


@router.post("", response_model=SkillPackageResponse)
async def upsert_skill(body: SkillUpsertRequest) -> SkillPackageResponse:
    """Upsert a skill package (JSON files map; must include SKILL.md)."""
    try:
        package = await asyncio.to_thread(_store().put, body.name, body.files)
        await asyncio.to_thread(upsert_skill_embedding, package["name"], package["files"])
    except (SkillValidationError, SkillNotFoundError, SkillsStoreError) as exc:
        raise _map_errors(exc) from exc
    return SkillPackageResponse(**package)


@router.delete("/{name}", response_model=SkillDeleteResponse)
async def delete_skill(name: str) -> SkillDeleteResponse:
    """Remove a skill directory and its search index row."""
    try:
        await asyncio.to_thread(_store().delete, name)
        await asyncio.to_thread(delete_skill_embedding, name)
    except (SkillValidationError, SkillNotFoundError, SkillsStoreError) as exc:
        raise _map_errors(exc) from exc
    return SkillDeleteResponse(name=name)
