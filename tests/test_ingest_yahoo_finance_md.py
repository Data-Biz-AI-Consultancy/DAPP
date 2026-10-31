"""Unit tests for Yahoo Finance chart → MotherDuck ingest (no network)."""

from datetime import datetime, timezone

from src.olap.data_ingestion import ingest_yahoo_finance_md as yahoo

SAMPLE_CHART = {
    "chart": {
        "result": [
            {
                "meta": {"symbol": "^GSPC"},
                "timestamp": [1784279536, 1784283136],
                "indicators": {
                    "quote": [
                        {
                            "open": [5000.0, 5005.0],
                            "high": [5010.0, 5015.0],
                            "low": [4990.0, 4995.0],
                            "close": [5005.0, 5010.0],
                            "volume": [1000000.0, 1100000.0],
                        }
                    ]
                },
            }
        ]
    }
}


def test_parse_yahoo_chart_payload():
    rows = yahoo.parse_yahoo_chart_payload(SAMPLE_CHART, symbol="^GSPC")
    assert len(rows) == 2
    assert rows[0]["symbol"] == "^GSPC"
    assert rows[0]["close_price"] == 5005.0
    assert rows[0]["price_timestamp"] == datetime.fromtimestamp(1784279536, tz=timezone.utc)
    assert rows[1]["volume"] == 1100000.0


def test_parse_yahoo_chart_empty_result():
    assert yahoo.parse_yahoo_chart_payload({"chart": {"result": []}}, symbol="X") == []


def test_load_symbols_default(monkeypatch):
    monkeypatch.delenv("YAHOO_SYMBOLS_JSON", raising=False)
    monkeypatch.delenv("YAHOO_SYMBOLS", raising=False)
    assert yahoo.load_symbols() == ["^GSPC", "^GDAXI"]


def test_load_symbols_csv(monkeypatch):
    monkeypatch.delenv("YAHOO_SYMBOLS_JSON", raising=False)
    monkeypatch.setenv("YAHOO_SYMBOLS", "^GSPC, AAPL")
    assert yahoo.load_symbols() == ["^GSPC", "AAPL"]


def test_load_symbols_json_object(monkeypatch):
    monkeypatch.setenv("YAHOO_SYMBOLS_JSON", '{"S&P500": "^GSPC", "DAX": "^GDAXI"}')
    assert yahoo.load_symbols() == ["^GSPC", "^GDAXI"]


def test_build_chart_url():
    url = yahoo.build_chart_url("^GSPC", interval="1h", range_val="5d")
    assert url == "https://query1.finance.yahoo.com/v8/finance/chart/^GSPC?interval=1h&range=5d"


def test_chart_range_from_lookback(monkeypatch):
    monkeypatch.delenv("YAHOO_CHART_RANGE", raising=False)
    monkeypatch.setenv("YAHOO_LOOKBACK_DAYS", "7")
    assert yahoo.chart_range() == "7d"
