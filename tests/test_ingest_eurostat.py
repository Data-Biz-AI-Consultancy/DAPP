"""Unit tests for Eurostat JSON-stat → MotherDuck ingest (no network)."""

from unittest.mock import MagicMock, patch

from src.olap.data_ingestion import ingest_eurostat as eurostat

SAMPLE_GDP = {
    "id": ["freq", "unit", "geo", "time"],
    "size": [1, 1, 1, 1],
    "dimension": {
        "freq": {"category": {"index": {"A": 0}, "label": {"A": "Annual"}}},
        "unit": {"category": {"index": {"MIO_EUR": 0}, "label": {}}},
        "geo": {"category": {"index": {"DE": 0}, "label": {"DE": "Germany"}}},
        "time": {"category": {"index": {"2023": 0}, "label": {}}},
    },
    "value": {"0": 1234.5},
}

SAMPLE_FX = {
    "size": [1, 1, 1, 2, 2],
    "value": {
        "0": 1.08,
        "1": 1.09,
        "2": 8.42,
        "3": 8.45,
    },
    "dimension": {
        "currency": {
            "category": {
                "index": {"USD": 0, "HKD": 1},
            }
        },
        "time": {
            "category": {
                "index": {"2026-07-16": 0, "2026-07-17": 1},
            }
        },
    },
}


def test_compute_flat_index():
    assert eurostat.compute_flat_index((0, 0, 0, 0), [1, 1, 1, 1]) == 0
    assert eurostat.compute_flat_index((0, 0, 0, 1), [1, 1, 1, 2]) == 1
    assert eurostat.compute_flat_index((0, 1, 0, 0), [1, 2, 1, 1]) == 1


def test_parse_regional_gdp():
    rows = eurostat.parse_regional_gdp(SAMPLE_GDP)
    assert len(rows) == 1
    assert rows[0]["geo_code"] == "DE"
    assert rows[0]["geo_name"] == "Germany"
    assert rows[0]["year"] == 2023
    assert rows[0]["gdp_value"] == 1234.5
    assert rows[0]["unit"] == "MIO_EUR"


def test_parse_fx_rates():
    rows = eurostat.parse_fx_rates(SAMPLE_FX)
    assert len(rows) == 4
    usd_eur = [r for r in rows if r["base_currency"] == "USD" and r["target_currency"] == "EUR"]
    assert len(usd_eur) == 2
    assert abs(usd_eur[0]["rate"] - (1.0 / 1.08)) < 1e-9
    eur_hkd = [r for r in rows if r["base_currency"] == "EUR" and r["target_currency"] == "HKD"]
    assert eur_hkd[0]["rate"] == 8.42


def test_load_geo_codes_default(monkeypatch):
    monkeypatch.delenv("EUROSTAT_GEO_CODES", raising=False)
    assert eurostat.load_geo_codes() == ["DE", "DE300"]


def test_load_geo_codes_csv(monkeypatch):
    monkeypatch.setenv("EUROSTAT_GEO_CODES", "DE, AT")
    assert eurostat.load_geo_codes() == ["DE", "AT"]


def test_build_dataset_url():
    url = eurostat.build_dataset_url(
        "namq_10_gdp",
        geo_codes=["DE"],
        extra_params="lastTimePeriod=8",
    )
    assert url.startswith(eurostat.EUROSTAT_DATA_BASE)
    assert "namq_10_gdp" in url
    assert "geo=DE" in url
    assert "lastTimePeriod=8" in url


@patch("src.olap.data_ingestion.ingest_eurostat.create_motherduck_pipeline")
@patch("src.olap.data_ingestion.ingest_eurostat.collect_eurostat_rows")
def test_run_ingestion_merges_all_resources(mock_collect, mock_pipeline_factory):
    mock_collect.return_value = {
        "regional_gdp": [{"geo_code": "DE", "geo_name": "Germany", "year": 2023, "gdp_value": 1.0, "unit": "X"}],
        "regional_crime_rates": [],
        "inflation": [],
        "quarterly_gdp": [],
        "unemployment": [],
        "house_price_index": [],
        "fx_rates": [],
    }
    mock_pipeline = MagicMock()
    mock_pipeline_factory.return_value = mock_pipeline

    eurostat.run_ingestion()

    mock_collect.assert_called_once()
    mock_pipeline_factory.assert_called_once_with(
        pipeline_name="eurostat_ingestion",
        dataset_name="s_euro_stat",
    )
    mock_pipeline.run.assert_called_once()
    resources = mock_pipeline.run.call_args[0][0]
    assert len(resources) == 7
