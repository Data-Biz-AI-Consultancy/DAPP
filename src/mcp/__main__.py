"""stdio entry: ``python -m src.mcp`` (local Cursor; no HTTP auth)."""

from src.mcp.server import mcp


def main() -> None:
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
