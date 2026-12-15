"""Retired: Notion → memory-staging writer.

Historical path wrote ops ``s_notion.pages`` into a dedicated memories store.
Hermes memories are lake-backed under ``hermes/{instance}/memories/``.
Re-ingest via ``POST /memory/ingest`` if needed.
"""

from __future__ import annotations


def run_ingestion(*_args, **_kwargs) -> None:
    raise RuntimeError(
        "Notion vectordb connector is retired. "
        "Re-ingest agent memories via POST /memory/ingest onto the private lake."
    )


def main() -> None:
    run_ingestion()


if __name__ == "__main__":
    main()
