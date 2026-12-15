"""Sync skill packages into lake skill embeddings for semantic search."""

from __future__ import annotations

import json
import logging
from typing import Any, Optional

from src.ai.hermes_layout import skill_embedding_key, skill_embeddings_prefix
from src.ai.memory.embeddings import encode_texts
from src.ai.skills.errors import SkillsStoreError
from src.ai.skills.frontmatter import parse_skill_frontmatter
from src.ai.skills.protocol import SkillsStore
from src.utils import lake_s3

logger = logging.getLogger("dapp.skills.index")

# Cap SKILL.md body text fed to the embedder (~8k chars).
_BODY_CAP = 8000

# In-process fallback when MEMORY/skills tests run without lake.
_MEMORY_INDEX: dict[str, dict[str, Any]] = {}
_USE_MEMORY = False


def use_memory_index(enabled: bool = True) -> None:
    """Toggle process-local skill embedding index (tests)."""
    global _USE_MEMORY
    _USE_MEMORY = enabled
    if enabled:
        _MEMORY_INDEX.clear()


def build_index_text(name: str, skill_md: str) -> tuple[str, Optional[str]]:
    """Build embed text from name + description + truncated SKILL.md body.

    Returns ``(text_to_embed, description)``.
    """
    _, description = parse_skill_frontmatter(skill_md)
    body = _body_after_frontmatter(skill_md).strip()
    if len(body) > _BODY_CAP:
        body = body[:_BODY_CAP]
    parts = [name]
    if description:
        parts.append(description)
    if body:
        parts.append(body)
    return "\n\n".join(parts), description


def upsert_skill_embedding(name: str, files: dict[str, str]) -> None:
    """Embed and upsert one skill into lake ``skills/_embeddings/{name}.json``."""
    skill_md = files.get("SKILL.md") or ""
    content, description = build_index_text(name, skill_md)
    metadata: dict[str, Any] = {}
    if description is not None:
        metadata["description"] = description
    try:
        vector = encode_texts([content])[0]
    except SkillsStoreError:
        raise
    except Exception as exc:
        logger.warning("skill embed failed for %s: %s", name, type(exc).__name__)
        raise SkillsStoreError("Skill embedding failed") from exc

    entry = {
        "id": name,
        "name": name,
        "content": content,
        "metadata": metadata,
        "embedding": vector,
        "source": "skills",
    }
    if _USE_MEMORY or not lake_s3.lake_configured():
        _MEMORY_INDEX[name] = entry
        return
    try:
        lake_s3.put_bytes(
            skill_embedding_key(name),
            json.dumps(entry).encode("utf-8"),
            content_type="application/json",
        )
    except Exception as exc:
        logger.warning("skill index upsert failed for %s: %s", name, type(exc).__name__)
        raise SkillsStoreError("Skill index update failed") from exc


def delete_skill_embedding(name: str) -> None:
    """Remove one skill embedding object."""
    if _USE_MEMORY or not lake_s3.lake_configured():
        _MEMORY_INDEX.pop(name, None)
        return
    try:
        key = skill_embedding_key(name)
        if lake_s3.head_key(key) is not None:
            lake_s3.delete_key(key)
    except Exception as exc:
        logger.warning("skill index delete failed for %s: %s", name, type(exc).__name__)
        raise SkillsStoreError("Skill index delete failed") from exc


def list_skill_embeddings() -> list[dict[str, Any]]:
    """Load all skill embedding objects (lake or in-memory)."""
    if _USE_MEMORY or not lake_s3.lake_configured():
        return [dict(v) for v in _MEMORY_INDEX.values()]
    try:
        listed = lake_s3.list_keys(skill_embeddings_prefix(), max_keys=1000)
    except Exception as exc:
        logger.warning("skill index list failed: %s", type(exc).__name__)
        raise SkillsStoreError("Skill index list failed") from exc
    rows: list[dict[str, Any]] = []
    for obj in listed.get("objects") or []:
        key = obj.get("key") if isinstance(obj, dict) else None
        if not key or not str(key).endswith(".json"):
            continue
        try:
            raw, _ = lake_s3.get_bytes(str(key))
            data = json.loads(raw.decode("utf-8"))
        except Exception:
            continue
        if isinstance(data, dict):
            rows.append(data)
    return rows


def reindex_skills(store: SkillsStore) -> dict[str, Any]:
    """Rebuild skill embeddings from the live skills store."""
    try:
        summaries = store.list()
    except SkillsStoreError:
        raise
    except Exception as exc:
        logger.warning("skill reindex list failed: %s", type(exc).__name__)
        raise SkillsStoreError("Skill reindex failed") from exc

    indexed = 0
    names: list[str] = []
    for summary in summaries:
        name = summary["name"]
        names.append(name)
        package = store.get(name)
        upsert_skill_embedding(name, package["files"])
        indexed += 1

    removed = _delete_orphans(names)
    return {
        "status": "success",
        "indexed": indexed,
        "removed": removed,
    }


def _delete_orphans(keep_names: list[str]) -> int:
    keep = set(keep_names)
    removed = 0
    if _USE_MEMORY or not lake_s3.lake_configured():
        for name in list(_MEMORY_INDEX.keys()):
            if name not in keep:
                del _MEMORY_INDEX[name]
                removed += 1
        return removed
    for row in list_skill_embeddings():
        name = str(row.get("name") or row.get("id") or "")
        if name and name not in keep:
            delete_skill_embedding(name)
            removed += 1
    return removed


def _body_after_frontmatter(skill_md: str) -> str:
    if not skill_md.startswith("---"):
        return skill_md
    rest = skill_md[3:]
    if rest.startswith("\r\n"):
        rest = rest[2:]
    elif rest.startswith("\n"):
        rest = rest[1:]
    else:
        return skill_md
    end = rest.find("\n---")
    if end < 0:
        return skill_md
    after = rest[end + len("\n---") :]
    if after.startswith("\r\n"):
        after = after[2:]
    elif after.startswith("\n"):
        after = after[1:]
    return after
