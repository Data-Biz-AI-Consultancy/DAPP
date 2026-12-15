"""MotherDuck → lake offload unit tests (MD read + lake put mocked)."""

from unittest.mock import MagicMock, patch

import pytest
from fastapi import HTTPException

from src.api import pipeline_runner as runner
from src.api.schemas import OffloadRequest
from src.olap import offload as offload_mod


def test_offload_request_schema_defaults():
    req = OffloadRequest()
    assert req.tables == []
    assert req.format == "parquet"
    filled = OffloadRequest(tables=["public_holidays"], format="jsonl")
    assert filled.tables == ["public_holidays"]
    assert filled.format == "jsonl"


def test_normalize_tables_default_and_bare_names():
    defaults = offload_mod.normalize_tables(None)
    assert defaults[0].startswith("t_jager.")
    assert offload_mod.normalize_tables(["public_holidays"]) == [
        "t_jager.public_holidays"
    ]
    assert offload_mod.normalize_tables(["t_jager.cdp_leads", "cdp_leads"]) == [
        "t_jager.cdp_leads"
    ]


def test_normalize_table_rejects_injection():
    with pytest.raises(offload_mod.OffloadValidationError):
        offload_mod.normalize_table_ref("t_jager.foo; drop table")


def test_rows_to_jsonl_and_parquet():
    rows = [{"id": 1, "name": "a"}, {"id": 2, "name": "b"}]
    jsonl = offload_mod.rows_to_jsonl(rows)
    assert b'"id": 1' in jsonl
    parquet = offload_mod.rows_to_parquet(rows)
    assert len(parquet) > 0
    empty = offload_mod.rows_to_parquet([])
    assert len(empty) > 0


def test_run_offload_writes_lake_keys():
    conn = MagicMock()
    result_proxy = MagicMock()
    result_proxy.description = [("id",), ("name",)]
    result_proxy.fetchall.return_value = [(1, "x")]
    conn.execute.return_value = result_proxy

    put_calls: list[tuple] = []

    def fake_put(key, body, content_type=None, metadata=None):
        put_calls.append((key, body, content_type, metadata))
        return key

    with patch.object(offload_mod, "connect_motherduck", return_value=conn):
        out = offload_mod.run_offload(
            tables=["public_holidays"],
            fmt="jsonl",
            conn=conn,
            put_bytes=fake_put,
            lake_configured=lambda: True,
            timestamp="20260315T120000Z",
        )

    assert out["pipeline"] == "offload"
    assert out["prefix"] == "raw/olap-offload/20260315T120000Z/"
    assert out["format"] == "jsonl"
    assert len(out["objects"]) == 1
    assert (
        out["objects"][0]["key"]
        == "raw/olap-offload/20260315T120000Z/t_jager__public_holidays.jsonl"
    )
    assert out["objects"][0]["rows"] == 1
    keys = [c[0] for c in put_calls]
    assert out["manifest_key"] in keys
    assert any(k.endswith(".jsonl") for k in keys)


def test_run_offload_503_when_lake_missing():
    with pytest.raises(offload_mod.OffloadNotConfiguredError):
        offload_mod.run_offload(
            tables=["public_holidays"],
            lake_configured=lambda: False,
        )


def test_pipeline_runner_maps_lake_miss_to_503():
    with patch(
        "src.olap.offload.run_offload",
        side_effect=offload_mod.OffloadNotConfiguredError("lake missing"),
    ):
        with pytest.raises(HTTPException) as exc:
            runner.run_offload(tables=["public_holidays"])
    assert exc.value.status_code == 503


def test_pipeline_runner_maps_validation_to_400():
    with patch(
        "src.olap.offload.run_offload",
        side_effect=offload_mod.OffloadValidationError("bad table"),
    ):
        with pytest.raises(HTTPException) as exc:
            runner.run_offload(tables=["!!!"])
    assert exc.value.status_code == 400


def test_offload_route_503(client, auth_headers):
    with patch(
        "src.api.routes.olap.run_offload",
        side_effect=HTTPException(status_code=503, detail="lake missing"),
    ):
        response = client.post("/run/offload", headers=auth_headers, json={})
    assert response.status_code == 503
