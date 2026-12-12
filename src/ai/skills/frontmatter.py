"""Light YAML frontmatter parser for skill name / description (no PyYAML dep)."""

from __future__ import annotations

from typing import Optional


def parse_skill_frontmatter(text: str) -> tuple[Optional[str], Optional[str]]:
    """Return ``(name, description)`` from a SKILL.md-style frontmatter block.

    Supports plain ``key: value``, quoted scalars, and simple folded (``>-`` / ``>``)
    or literal (``|``) blocks for ``description``. Missing or unparsable fields
    become ``None``.
    """
    if not text.startswith("---"):
        return None, None
    rest = text[3:]
    if rest.startswith("\r\n"):
        rest = rest[2:]
    elif rest.startswith("\n"):
        rest = rest[1:]
    else:
        return None, None

    end = rest.find("\n---")
    if end < 0:
        return None, None
    block = rest[:end]
    return _parse_block(block)


def _parse_block(block: str) -> tuple[Optional[str], Optional[str]]:
    name: Optional[str] = None
    description: Optional[str] = None
    lines = block.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            i += 1
            continue
        if ":" not in line:
            i += 1
            continue
        key, _, raw = line.partition(":")
        key = key.strip()
        raw = raw.strip()
        if key == "name":
            name = _scalar(raw)
            i += 1
        elif key == "description":
            value, consumed = _value_with_block(raw, lines, i + 1)
            description = value
            i = consumed
        else:
            # Skip unknown keys, including nested block scalars.
            _, consumed = _value_with_block(raw, lines, i + 1)
            i = consumed
    return name, description


def _scalar(raw: str) -> Optional[str]:
    if not raw:
        return None
    if (raw.startswith('"') and raw.endswith('"')) or (
        raw.startswith("'") and raw.endswith("'")
    ):
        return raw[1:-1]
    return raw


def _value_with_block(
    raw: str, lines: list[str], next_i: int
) -> tuple[Optional[str], int]:
    """Parse a scalar or indented block starting at ``next_i``; return value + index."""
    if raw in (">", ">-", "|", "|-", "|+"):
        return _read_indented_block(lines, next_i, fold=raw.startswith(">"))
    if not raw:
        # Implicit block: indented lines follow.
        if next_i < len(lines) and lines[next_i].startswith((" ", "\t")):
            return _read_indented_block(lines, next_i, fold=True)
        return None, next_i
    return _scalar(raw), next_i


def _read_indented_block(
    lines: list[str], start: int, *, fold: bool
) -> tuple[Optional[str], int]:
    parts: list[str] = []
    i = start
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            parts.append("")
            i += 1
            continue
        if not line.startswith((" ", "\t")):
            break
        parts.append(line.strip())
        i += 1
    if not parts:
        return None, i
    if fold:
        # Collapse blank-separated paragraphs like YAML folded style (approx).
        text = " ".join(p if p else "\n" for p in parts)
        text = " ".join(text.split())
        return text or None, i
    return "\n".join(parts) or None, i
