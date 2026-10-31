"""Eurostat JSON-stat API → MotherDuck `s_euro_stat` (no Postgres staging)."""

from __future__ import annotations

import os
import sys
import time
from typing import Any, Dict, Iterable, Iterator, List, Optional, Tuple

import dlt
import httpx

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from utils import create_motherduck_pipeline, get_http_headers, setup_logging

logger = setup_logging("ingest-eurostat")

os.environ["SCHEMA__MAX_TABLE_NESTING"] = "0"

EUROSTAT_DATA_BASE = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data"

DEFAULT_GEO_CODES: List[str] = ["DE", "DE300"]


def load_geo_codes() -> List[str]:
    raw = os.getenv("EUROSTAT_GEO_CODES", "").strip()
    if not raw:
        return list(DEFAULT_GEO_CODES)
    codes = [c.strip() for c in raw.split(",") if c.strip()]
    if not codes:
        raise ValueError("EUROSTAT_GEO_CODES must contain at least one geo code")
    return codes


def _geo_query_params(geo_codes: Iterable[str]) -> str:
    return "&".join(f"geo={code}" for code in geo_codes)


def build_dataset_url(
    dataset_code: str,
    *,
    geo_codes: Iterable[str],
    extra_params: str = "",
) -> str:
    geo_part = _geo_query_params(geo_codes)
    base = f"{EUROSTAT_DATA_BASE}/{dataset_code}?format=json&lang=en&{geo_part}"
    if extra_params:
        return f"{base}&{extra_params}"
    return base


def compute_flat_index(indices: Tuple[int, ...], size: List[int]) -> int:
    idx = 0
    stride = 1
    for i in range(len(indices) - 1, -1, -1):
        idx += indices[i] * stride
        stride *= size[i]
    return idx


def _lookup_value(values: Dict[Any, Any], flat_idx: int) -> Optional[float]:
    raw = values.get(str(flat_idx))
    if raw is None:
        raw = values.get(flat_idx)
    if raw is None:
        return None
    return float(raw)


def iter_json_stat_cells(data: Dict[str, Any]) -> Iterator[Tuple[Dict[str, str], Optional[float]]]:
    """Yield (dimension_key_map, value) for each cell in a Eurostat JSON-stat payload."""
    dimensions = data.get("dimension") or {}
    dim_ids: List[str] = list(data.get("id") or [])
    if not dim_ids:
        dim_ids = list(dimensions.keys())
    size: List[int] = list(data.get("size") or [])
    values = data.get("value") or {}

    ordered_keys: List[List[str]] = []
    for dim_id in dim_ids:
        cat = dimensions[dim_id]["category"]
        index_map = cat["index"]
        keys = [k for k, _ in sorted(index_map.items(), key=lambda kv: kv[1])]
        ordered_keys.append(keys)

    def walk(level: int, indices: List[int], keys_so_far: Dict[str, str]) -> Iterator[Tuple[Dict[str, str], Optional[float]]]:
        if level == len(dim_ids):
            flat_idx = compute_flat_index(tuple(indices), size)
            yield keys_so_far.copy(), _lookup_value(values, flat_idx)
            return
        dim_id = dim_ids[level]
        index_map = dimensions[dim_id]["category"]["index"]
        for key in ordered_keys[level]:
            keys_so_far[dim_id] = key
            indices.append(int(index_map[key]))
            yield from walk(level + 1, indices, keys_so_far)
            indices.pop()
            del keys_so_far[dim_id]

    yield from walk(0, [], {})


def _geo_label(data: Dict[str, Any], geo_code: str) -> str:
    dimensions = data.get("dimension") or {}
    labels = ((dimensions.get("geo") or {}).get("category") or {}).get("label") or {}
    return str(labels.get(geo_code) or geo_code)


def _dim_label(data: Dict[str, Any], dim_name: str, code: str) -> str:
    dimensions = data.get("dimension") or {}
    labels = ((dimensions.get(dim_name) or {}).get("category") or {}).get("label") or {}
    return str(labels.get(code) or code)


def parse_regional_gdp(data: Dict[str, Any]) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    for dims, val in iter_json_stat_cells(data):
        if val is None:
            continue
        geo = dims.get("geo", "")
        time_val = dims.get("time", "")
        rows.append(
            {
                "geo_code": geo,
                "geo_name": _geo_label(data, geo),
                "year": int(time_val),
                "gdp_value": val,
                "unit": dims.get("unit", ""),
            }
        )
    logger.info("regional_gdp rows=%s", len(rows))
    return rows


def parse_regional_crime_rates(data: Dict[str, Any]) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    for dims, val in iter_json_stat_cells(data):
        if val is None:
            continue
        geo = dims.get("geo", "")
        iccs = dims.get("iccs", "")
        rows.append(
            {
                "geo_code": geo,
                "geo_name": _geo_label(data, geo),
                "year": int(dims.get("time", "0")),
                "offence_category": _dim_label(data, "iccs", iccs),
                "crime_count": val,
                "unit": dims.get("unit", ""),
            }
        )
    logger.info("regional_crime_rates rows=%s", len(rows))
    return rows


def parse_inflation(data: Dict[str, Any]) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    coicop_dim = "coicop18" if "coicop18" in (data.get("id") or []) else "coicop"
    for dims, val in iter_json_stat_cells(data):
        if val is None:
            continue
        geo = dims.get("geo", "")
        coicop = dims.get(coicop_dim, "")
        rows.append(
            {
                "geo_code": geo,
                "geo_name": _geo_label(data, geo),
                "time": dims.get("time", ""),
                "coicop_code": coicop,
                "coicop_name": _dim_label(data, coicop_dim, coicop),
                "unit": dims.get("unit", ""),
                "value": val,
            }
        )
    logger.info("inflation rows=%s", len(rows))
    return rows


def parse_quarterly_gdp(data: Dict[str, Any]) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    for dims, val in iter_json_stat_cells(data):
        if val is None:
            continue
        geo = dims.get("geo", "")
        rows.append(
            {
                "geo_code": geo,
                "geo_name": _geo_label(data, geo),
                "time": dims.get("time", ""),
                "na_item": dims.get("na_item", ""),
                "unit": dims.get("unit", ""),
                "s_adj": dims.get("s_adj", ""),
                "value": val,
            }
        )
    logger.info("quarterly_gdp rows=%s", len(rows))
    return rows


def parse_unemployment(data: Dict[str, Any]) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    for dims, val in iter_json_stat_cells(data):
        if val is None:
            continue
        geo = dims.get("geo", "")
        rows.append(
            {
                "geo_code": geo,
                "geo_name": _geo_label(data, geo),
                "time": dims.get("time", ""),
                "age": dims.get("age", ""),
                "sex": dims.get("sex", ""),
                "unit": dims.get("unit", ""),
                "s_adj": dims.get("s_adj", ""),
                "value": val,
            }
        )
    logger.info("unemployment rows=%s", len(rows))
    return rows


def parse_house_price_index(data: Dict[str, Any]) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    for dims, val in iter_json_stat_cells(data):
        if val is None:
            continue
        geo = dims.get("geo", "")
        rows.append(
            {
                "geo_code": geo,
                "geo_name": _geo_label(data, geo),
                "time": dims.get("time", ""),
                "purchase": dims.get("purchase", ""),
                "unit": dims.get("unit", ""),
                "value": val,
            }
        )
    logger.info("house_price_index rows=%s", len(rows))
    return rows


def parse_fx_rates(data: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Parse `ert_bil_eur_d` into USD/EUR and EUR/HKD rows (same logic as Jager OLTP FX ingest)."""
    dimensions = data.get("dimension") or {}
    values = data.get("value") or {}
    size = data.get("size") or []

    if "currency" not in dimensions or "time" not in dimensions:
        logger.error("FX payload missing currency or time dimension")
        return []

    currency_index = dimensions["currency"]["category"]["index"]
    time_index = dimensions["time"]["category"]["index"]
    currency_keys = [k for k, _ in sorted(currency_index.items(), key=lambda kv: kv[1])]
    time_keys = [k for k, _ in sorted(time_index.items(), key=lambda kv: kv[1])]
    time_size = size[4] if len(size) > 4 else len(time_keys)

    rates_by_date: Dict[str, Dict[str, float]] = {}
    for currency in currency_keys:
        i_currency = currency_index[currency]
        for time_val in time_keys:
            i_time = time_index[time_val]
            idx = i_currency * time_size + i_time
            val = _lookup_value(values, idx)
            if val is not None:
                rates_by_date.setdefault(time_val, {})[currency] = val

    rows: List[Dict[str, Any]] = []
    for date_val, rates in rates_by_date.items():
        usd = rates.get("USD")
        if usd is not None and usd != 0:
            rows.append(
                {
                    "base_currency": "USD",
                    "target_currency": "EUR",
                    "rate": float(1.0 / usd),
                    "rate_date": date_val,
                }
            )
        hkd = rates.get("HKD")
        if hkd is not None:
            rows.append(
                {
                    "base_currency": "EUR",
                    "target_currency": "HKD",
                    "rate": float(hkd),
                    "rate_date": date_val,
                }
            )
    logger.info("fx_rates rows=%s", len(rows))
    return rows


def fetch_eurostat_json(
    url: str,
    *,
    retries: int = 2,
    timeout: float = 30.0,
) -> Dict[str, Any]:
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
            logger.warning("Eurostat fetch failed attempt=%s url=%s: %s", attempt + 1, url, exc)
            if attempt < retries:
                time.sleep(1.0 * (attempt + 1))
    raise RuntimeError(f"Failed to fetch {url}: {last_err}")


def collect_eurostat_rows(geo_codes: List[str]) -> Dict[str, List[Dict[str, Any]]]:
    geo_q = _geo_query_params(geo_codes)
    urls = {
        "regional_gdp": build_dataset_url(
            "nama_10r_3gdp",
            geo_codes=geo_codes,
            extra_params="unit=MIO_EUR",
        ),
        "regional_crime_rates": f"{EUROSTAT_DATA_BASE}/crim_gen_reg?format=json&lang=en&{geo_q}",
        "inflation": build_dataset_url(
            "prc_hicp_minr",
            geo_codes=geo_codes,
            extra_params="lastTimePeriod=12",
        ),
        "quarterly_gdp": build_dataset_url(
            "namq_10_gdp",
            geo_codes=geo_codes,
            extra_params="lastTimePeriod=8",
        ),
        "unemployment": build_dataset_url(
            "une_rt_m",
            geo_codes=geo_codes,
            extra_params="lastTimePeriod=12",
        ),
        "house_price_index": build_dataset_url(
            "prc_hpi_q",
            geo_codes=geo_codes,
            extra_params="lastTimePeriod=8",
        ),
        "fx_rates": (
            f"{EUROSTAT_DATA_BASE}/ert_bil_eur_d?format=json&lang=en"
            "&currency=USD&currency=HKD&lastTimePeriod=10"
        ),
    }
    parsers = {
        "regional_gdp": parse_regional_gdp,
        "regional_crime_rates": parse_regional_crime_rates,
        "inflation": parse_inflation,
        "quarterly_gdp": parse_quarterly_gdp,
        "unemployment": parse_unemployment,
        "house_price_index": parse_house_price_index,
        "fx_rates": parse_fx_rates,
    }

    out: Dict[str, List[Dict[str, Any]]] = {k: [] for k in urls}
    for i, (name, url) in enumerate(urls.items()):
        if i > 0:
            time.sleep(0.35)
        try:
            payload = fetch_eurostat_json(url)
            out[name] = parsers[name](payload)
        except Exception as exc:  # noqa: BLE001
            logger.error("Skipping dataset=%s: %s", name, exc)
    return out


def run_ingestion():
    os.environ["SCHEMA__MAX_TABLE_NESTING"] = "0"
    geo_codes = load_geo_codes()
    logger.info("Eurostat JSON-stat → MotherDuck (geo=%s)", geo_codes)

    collected = collect_eurostat_rows(geo_codes)

    @dlt.resource(
        name="regional_gdp",
        write_disposition="merge",
        primary_key=("geo_code", "year", "unit"),
    )
    def regional_gdp_resource():
        yield from collected["regional_gdp"]

    @dlt.resource(
        name="regional_crime_rates",
        write_disposition="merge",
        primary_key=("geo_code", "year", "offence_category", "unit"),
    )
    def regional_crime_rates_resource():
        yield from collected["regional_crime_rates"]

    @dlt.resource(
        name="inflation",
        write_disposition="merge",
        primary_key=("geo_code", "time", "coicop_code", "unit"),
    )
    def inflation_resource():
        yield from collected["inflation"]

    @dlt.resource(
        name="quarterly_gdp",
        write_disposition="merge",
        primary_key=("geo_code", "time", "na_item", "unit", "s_adj"),
    )
    def quarterly_gdp_resource():
        yield from collected["quarterly_gdp"]

    @dlt.resource(
        name="unemployment",
        write_disposition="merge",
        primary_key=("geo_code", "time", "age", "sex", "unit", "s_adj"),
    )
    def unemployment_resource():
        yield from collected["unemployment"]

    @dlt.resource(
        name="house_price_index",
        write_disposition="merge",
        primary_key=("geo_code", "time", "purchase", "unit"),
    )
    def house_price_index_resource():
        yield from collected["house_price_index"]

    @dlt.resource(
        name="fx_rates",
        write_disposition="merge",
        primary_key=("base_currency", "target_currency", "rate_date"),
        columns={
            "base_currency": {"data_type": "text"},
            "target_currency": {"data_type": "text"},
            "rate": {"data_type": "double"},
            "rate_date": {"data_type": "text"},
        },
    )
    def fx_rates_resource():
        yield from collected["fx_rates"]

    pipeline = create_motherduck_pipeline(
        pipeline_name="eurostat_ingestion",
        dataset_name="s_euro_stat",
    )
    resources = [
        regional_gdp_resource,
        regional_crime_rates_resource,
        inflation_resource,
        quarterly_gdp_resource,
        unemployment_resource,
        house_price_index_resource,
        fx_rates_resource,
    ]
    load_info = pipeline.run(resources)
    logger.info("Eurostat ingestion completed:\n%s", load_info)


if __name__ == "__main__":
    run_ingestion()
