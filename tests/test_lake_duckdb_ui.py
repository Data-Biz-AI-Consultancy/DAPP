"""DuckDB UI sidecar helpers (no live ui extension required)."""

from __future__ import annotations

import socket
import threading
import time
from unittest.mock import MagicMock

import pytest

from src.lake.duckdb_ui import (
    LakeUiConfigurationError,
    _bucket_relative_key,
    _raw_relative_key,
    _safe_ident,
    configure_lake_s3_connection,
    lake_catalog_path,
    lake_database_name,
    parse_port,
    require_lake_env,
    run_tcp_proxy,
    ui_upstream_hosts,
)
from src.lake.service import _duck_endpoint
from src.utils.lake_s3 import LakeS3Settings, clear_lake_s3_cache


@pytest.fixture
def lake_env(monkeypatch):
    monkeypatch.setenv("LAKE_S3_ENDPOINT", "http://dapp-seaweed:9000")
    monkeypatch.setenv("LAKE_S3_ACCESS_KEY", "test-access")
    monkeypatch.setenv("LAKE_S3_SECRET_KEY", "test-secret")
    monkeypatch.setenv("LAKE_S3_BUCKET", "dapp-private")
    monkeypatch.setenv("LAKE_S3_REGION", "us-east-1")
    monkeypatch.setenv("LAKE_S3_PATH_STYLE", "true")
    clear_lake_s3_cache()
    yield
    clear_lake_s3_cache()


def test_duck_endpoint_strips_scheme_and_slash():
    assert _duck_endpoint("http://dapp-seaweed:9000/") == "dapp-seaweed:9000"
    assert _duck_endpoint("https://r2.example.com") == "r2.example.com"


def test_parse_port_defaults(monkeypatch):
    monkeypatch.delenv("DAPP_DUCKDB_UI_PORT", raising=False)
    assert parse_port("DAPP_DUCKDB_UI_PORT", 4213) == 4213


def test_parse_port_env(monkeypatch):
    monkeypatch.setenv("DAPP_DUCKDB_UI_PORT", "4321")
    assert parse_port("DAPP_DUCKDB_UI_PORT", 4213) == 4321
    monkeypatch.setenv("DAPP_DUCKDB_UI_PORT", "nope")
    with pytest.raises(LakeUiConfigurationError):
        parse_port("DAPP_DUCKDB_UI_PORT", 4213)


def test_require_lake_env_missing(monkeypatch):
    monkeypatch.delenv("LAKE_S3_ENDPOINT", raising=False)
    monkeypatch.delenv("LAKE_S3_ACCESS_KEY", raising=False)
    monkeypatch.delenv("LAKE_S3_SECRET_KEY", raising=False)
    monkeypatch.delenv("LAKE_S3_BUCKET", raising=False)
    clear_lake_s3_cache()
    with pytest.raises(LakeUiConfigurationError):
        require_lake_env()


def test_require_lake_env_ok(lake_env):
    settings = require_lake_env()
    assert settings.bucket == "dapp-private"
    assert settings.endpoint == "http://dapp-seaweed:9000"


def test_configure_lake_s3_connection_sets_httpfs_and_s3():
    con = MagicMock()
    settings = LakeS3Settings(
        endpoint="http://dapp-seaweed:9000",
        access_key="ak",
        secret_key="sk",
        bucket="dapp-private",
        region="us-east-1",
        path_style=True,
    )
    configure_lake_s3_connection(con, settings)
    sql_calls = [c.args[0] for c in con.execute.call_args_list]
    assert any("INSTALL httpfs" in s for s in sql_calls)
    secret_sql = next(s for s in sql_calls if "CREATE OR REPLACE SECRET dapp_lake" in s)
    assert "ENDPOINT 'dapp-seaweed:9000'" in secret_sql
    assert "URL_STYLE 'path'" in secret_sql
    assert "SCOPE 's3://dapp-private/'" in secret_sql
    assert "SET s3_endpoint='dapp-seaweed:9000';" in sql_calls
    assert "SET s3_url_style='path';" in sql_calls
    assert any(s == "SET s3_use_ssl=false;" for s in sql_calls)


def test_lake_catalog_path_uses_bucket_stem(lake_env):
    settings = require_lake_env()
    assert lake_catalog_path(settings) == "/tmp/dapp_private.duckdb"


def test_safe_ident_and_bucket_relative_key():
    assert _safe_ident("Samples") == "samples"
    assert _safe_ident("9demo") == "f_9demo"
    assert lake_database_name("dapp-private") == "dapp_private"
    assert (
        _bucket_relative_key(
            "s3://dapp-private/raw/samples/demo.csv", "dapp-private"
        )
        == "raw/samples/demo.csv"
    )
    assert (
        _raw_relative_key("s3://dapp-private/raw/samples/demo.csv", "dapp-private")
        == "samples/demo.csv"
    )
    assert _raw_relative_key("s3://other/raw/x.csv", "dapp-private") is None


def test_tcp_proxy_forwards_payload():
    received: list[bytes] = []
    backend = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    backend.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    backend.bind(("127.0.0.1", 0))
    backend.listen(1)
    backend_port = backend.getsockname()[1]

    def serve_once() -> None:
        conn, _ = backend.accept()
        received.append(conn.recv(64))
        conn.sendall(b"ok")
        conn.close()
        backend.close()

    threading.Thread(target=serve_once, daemon=True).start()

    proxy_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    proxy_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    proxy_sock.bind(("127.0.0.1", 0))
    proxy_port = proxy_sock.getsockname()[1]
    proxy_sock.close()

    stop = threading.Event()
    threading.Thread(
        target=run_tcp_proxy,
        kwargs={
            "listen_host": "127.0.0.1",
            "listen_port": proxy_port,
            "target_host": "127.0.0.1",
            "target_port": backend_port,
            "stop_event": stop,
        },
        daemon=True,
    ).start()
    time.sleep(0.05)

    client = socket.create_connection(("127.0.0.1", proxy_port))
    client.sendall(b"ping")
    assert client.recv(16) == b"ok"
    client.close()
    stop.set()
    assert received == [b"ping"]


def test_ui_upstream_hosts_avoids_proxy_loop_on_shared_port():
    assert ui_upstream_hosts(listen_port=4213, target_port=4213) == ("::1",)
    assert ui_upstream_hosts(listen_port=4213, target_port=14213) == (
        "::1",
        "127.0.0.1",
    )


def test_module_imports():
    import src.lake.duckdb_ui as mod

    assert callable(mod.main)