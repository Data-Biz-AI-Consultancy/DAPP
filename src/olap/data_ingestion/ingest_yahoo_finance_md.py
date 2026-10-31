"""Yahoo Finance chart API → MotherDuck `s_yahoo_finance` (no Postgres)."""

from __future__ import annotations

import json
import os
import sys
import time
from datetime import datetime, timezone
from typing import Any, Dict, Iterable, List, Optional

import dlt
import httpx

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from utils import create_motherduck_pipeline, get_http_headers, setup_logging

logger = setup_logging("ingest-yahoo-finance-md")

os.environ["SCHEMA__MAX_TABLE_NESTING"] = "0"

YAHOO_CHART_BASE = "https://query1.finance.yahoo.com/v8/finance/chart"

DEFAULT_SYMBOLS: List[str] = ["^GSPC", "^GDAXI"]


def load_symbols() -> List[str]:
    """Resolve ticker symbols from env (JSON array/object or comma-separated list)."""
    raw_json = os.getenv("YAHOO_SYMBOLS_JSON", "").strip()
    if raw_json:
        data = json.loads(raw_json)
        if isinstance(data, dict):
            symbols = [str(v).strip() for v in data.values() if str(v).strip()]
        elif isinstance(data, list):
            symbols = [str(s).strip() for s in data if str(s).strip()]
        else:
            raise ValueError("YAHOO_SYMBOLS_JSON must be a JSON array or object")
        if not symbols:
            raise ValueError("YAHOO_SYMBOLS_JSON must not be empty")
        return symbols

    raw_csv = os.getenv("YAHOO_SYMBOLS", "").strip()
    if raw_csv:
        symbols = [s.strip() for s in raw_csv.split(",") if s.strip()]
        if not symbols:
            raise ValueError("YAHOO_SYMBOLS must contain at least one symbol")
        return symbols

    return list(DEFAULT_SYMBOLS)


def chart_interval() -> str:
    return os.getenv("YAHOO_CHART_INTERVAL", "1h").strip() or "1h"


def chart_range() -> str:
    explicit = os.getenv("YAHOO_CHART_RANGE", "").strip()
    if explicit:
        return explicit
    lookback_days = int(os.getenv("YAHOO_LOOKBACK_DAYS", "5"))
    return f"{lookback_days}d"


def build_chart_url(symbol: str, *, interval: str, range_val: str) -> str:
    return f"{YAHOO_CHART_BASE}/{symbol}?interval={interval}&range={range_val}"


def parse_yahoo_chart_payload(data: dict, *, symbol: str) -> List[Dict[str, Any]]:
    """Parse Yahoo v8 chart JSON into `s_yahoo_finance.stock_prices`-shaped rows."""
    chart = data.get("chart") or {}
    results = chart.get("result") or []
    if not results:
        logger.warning("No chart result for symbol=%s", symbol)
        return []

    result = results[0]
    timestamps = result.get("timestamp") or []
    quote_list = (result.get("indicators") or {}).get("quote") or []
    if not quote_list:
        logger.warning("No quote indicators for symbol=%s", symbol)
        return []

    quote = quote_list[0]
    opens = quote.get("open") or []
    highs = quote.get("high") or []
    lows = quote.get("low") or []
    closes = quote.get("close") or []
    volumes = quote.get("volume") or []

    rows: List[Dict[str, Any]] = []
    for i, ts in enumerate(timestamps):
        if ts is None:
            continue
        if i >= len(closes) or closes[i] is None:
            continue
        rows.append(
            {
                "symbol": symbol,
                "price_timestamp": datetime.fromtimestamp(int(ts), tz=timezone.utc),
                "open_price": float(opens[i]) if i < len(opens) and opens[i] is not None else None,
                "high_price": float(highs[i]) if i < len(highs) and highs[i] is not None else None,
                "low_price": float(lows[i]) if i < len(lows) and lows[i] is not None else None,
                "close_price": float(closes[i]),
                "volume": float(volumes[i]) if i < len(volumes) and volumes[i] is not None else None,
            }
        )
    logger.info("symbol=%s bars=%s", symbol, len(rows))
    return rows


def fetch_yahoo_chart(
    symbol: str,
    *,
    interval: str,
    range_val: str,
    retries: int = 2,
    timeout: float = 15.0,
) -> dict:
    url = build_chart_url(symbol, interval=interval, range_val=range_val)
    headers = get_http_headers()
    last_err: Optional[Exception] = None
    for attempt in range(retries + 1):
        try:
            with httpx.Client(headers=headers, follow_redirects=True) as client:
                resp = client.get(url, timeout=timeout)
                resp.raise_for_status()
                return resp.json()
        except Exception as exc:  # noqa: BLE001
            last_err = exc
            logger.warning(
                "Yahoo chart fetch failed symbol=%s attempt=%s: %s",
                symbol,
                attempt + 1,
                exc,
            )
            if attempt < retries:
                time.sleep(1.0 * (attempt + 1))
    raise RuntimeError(f"Failed to fetch {url}: {last_err}")


def collect_stock_price_rows(
    symbols: Iterable[str],
    *,
    interval: str,
    range_val: str,
) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    for i, symbol in enumerate(symbols):
        if i > 0:
            time.sleep(0.5)
        try:
            payload = fetch_yahoo_chart(symbol, interval=interval, range_val=range_val)
        except Exception as exc:  # noqa: BLE001
            logger.error("Skipping symbol=%s: %s", symbol, exc)
            continue
        rows.extend(parse_yahoo_chart_payload(payload, symbol=symbol))
    return rows


def run_ingestion():
    os.environ["SCHEMA__MAX_TABLE_NESTING"] = "0"
    symbols = load_symbols()
    interval = chart_interval()
    range_val = chart_range()
    logger.info(
        "Yahoo Finance chart → MotherDuck (symbols=%s interval=%s range=%s)",
        len(symbols),
        interval,
        range_val,
    )

    rows = collect_stock_price_rows(symbols, interval=interval, range_val=range_val)

    @dlt.resource(
        name="stock_prices",
        write_disposition="merge",
        primary_key=("symbol", "price_timestamp"),
        # Use double (not decimal): Yahoo floats are binary IEEE; PyArrow Decimal128
        # rescale fails with "data loss" on many OHLCV values during dlt normalize.
        columns={
            "symbol": {"data_type": "text"},
            "price_timestamp": {"data_type": "timestamp"},
            "open_price": {"data_type": "double", "nullable": True},
            "high_price": {"data_type": "double", "nullable": True},
            "low_price": {"data_type": "double", "nullable": True},
            "close_price": {"data_type": "double", "nullable": True},
            "volume": {"data_type": "double", "nullable": True},
        },
    )
    def stock_prices():
        yield from rows

    pipeline = create_motherduck_pipeline(
        pipeline_name="yahoo_finance_ingestion",
        dataset_name="s_yahoo_finance",
    )
    load_info = pipeline.run(stock_prices())
    logger.info("Yahoo Finance ingestion completed:\n%s", load_info)


if __name__ == "__main__":
    run_ingestion()
