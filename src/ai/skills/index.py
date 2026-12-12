"""Sync skill packages into embeddings.skills for semantic search."""

from __future__ import annotations

import json
import logging
from typing import Any, Optional

from sqlalchemy import bindparam, text

from src.ai.memory.embeddings import encode_texts, to_pgvector
from src.ai.skills.errors import SkillsStoreError
from src.ai.skills.frontmatter import parse_skill_frontmatter
from src.ai.skills.protocol import SkillsStore
from src.utils.db_clients import get_vector_db_engine

logger = logging.getLogger("dapp.skills.index")

# Cap SKILL.md body text fed to the embedder (~8k chars).
_BODY_CAP = 8000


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
    """Embed and upsert one skill into ``embeddings.skills``."""
    skill_md = files.get("SKILL.md") or ""
    content, description = build_index_text(name, skill_md)
    metadata: dict[str, Any] = {}
    if description is not None:
        metadata["description"] = description
    try:
        vector = encode_texts([content])[0]
        literal = to_pgvector(vector)
    except SkillsStoreError:
        raise
    except Exception as exc:
        logger.warning("skill embed failed for %s: %s", name, type(exc).__name__)
        raise SkillsStoreError("Skill embedding failed") from exc

    engine = get_vector_db_engine()
    try:
        with engine.begin() as conn:
            conn.execute(
                text(
                    """
                    INSERT INTO embeddings.skills (name, content, embedding, metadata, updated_at)
                    VALUES (
                        :name,
                        :content,
                        CAST(:embedding AS extensions.vector),
                        CAST(:metadata AS jsonb),
                        NOW()
                    )
                    ON CONFLICT (name) DO UPDATE SET
                        content = EXCLUDED.content,
                        embedding = EXCLUDED.embedding,
                        metadata = EXCLUDED.metadata,
                        updated_at = NOW()
                    """
                ),
                {
                    "name": name,
                    "content": content,
                    "embedding": literal,
                    "metadata": json.dumps(metadata),
                },
            )
    except SkillsStoreError:
        raise
    except Exception as exc:
        logger.warning("skill index upsert failed for %s: %s", name, type(exc).__name__)
        raise SkillsStoreError("Skill index update failed") from exc
    finally:
        engine.dispose()


def delete_skill_embedding(name: str) -> None:
    """Remove one skill row from ``embeddings.skills``."""
    engine = get_vector_db_engine()
    try:
        with engine.begin() as conn:
            conn.execute(
                text("DELETE FROM embeddings.skills WHERE name = :name"),
                {"name": name},
            )
    except Exception as exc:
        logger.warning("skill index delete failed for %s: %s", name, type(exc).__name__)
        raise SkillsStoreError("Skill index delete failed") from exc
    finally:
        engine.dispose()


def reindex_skills(store: SkillsStore) -> dict[str, Any]:
    """Rebuild ``embeddings.skills`` from the live skills store."""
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
    engine = get_vector_db_engine()
    try:
        with engine.begin() as conn:
            if not keep_names:
                result = conn.execute(text("DELETE FROM embeddings.skills"))
            else:
                statement = text(
                    """
                    DELETE FROM embeddings.skills
                    WHERE name NOT IN :keep
                    """
                ).bindparams(bindparam("keep", expanding=True))
                result = conn.execute(statement, {"keep": list(keep_names)})
            return int(result.rowcount or 0)
    except Exception as exc:
        logger.warning("skill orphan cleanup failed: %s", type(exc).__name__)
        raise SkillsStoreError("Skill reindex failed") from exc
    finally:
        engine.dispose()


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
