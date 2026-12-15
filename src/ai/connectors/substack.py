"""Retired: Substack RSS → memory-staging writer.

Historical path staged Substack posts into a dedicated memories store.
Use ``POST /memory/ingest`` for Hermes lake memories.
"""

from __future__ import annotations

from typing import Any, Dict, Optional


def run_ingestion(lookback_days: Optional[int] = None) -> Dict[str, Any]:
    raise RuntimeError(
        "Substack vectordb connector is retired. "
        "Re-ingest agent memories via POST /memory/ingest onto the private lake."
    )


def main() -> None:
    run_ingestion()


if __name__ == "__main__":
    main()
