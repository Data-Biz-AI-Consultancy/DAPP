"""CLI: ``python -m ai.connectors.notion {ops|manual|vectordb}``."""

from __future__ import annotations

import argparse
import sys


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="ai.connectors.notion")
    sub = parser.add_subparsers(dest="mode", required=True)

    ops = sub.add_parser("ops", help="Notion API → ops Postgres s_notion")
    ops.add_argument("database_id", nargs="?", default=None)
    ops.add_argument("--full", action="store_true")
    ops.add_argument("--lookback-days", type=int, default=7)

    sub.add_parser("manual", help="Notion API → ops Postgres s_manual")
    sub.add_parser(
        "vectordb",
        help="Ops s_notion.pages → VectorDB m_staging.notion_pages",
    )

    args = parser.parse_args(argv)

    if args.mode == "ops":
        from .ops import run_ingestion

        run_ingestion(
            args.database_id,
            full_ingestion=args.full,
            lookback_days=args.lookback_days,
        )
    elif args.mode == "manual":
        from .manual import run_ingestion

        run_ingestion()
    elif args.mode == "vectordb":
        from .vectordb import run_ingestion

        run_ingestion()
    else:
        parser.error(f"unknown mode {args.mode!r}")


if __name__ == "__main__":
    main(sys.argv[1:])
