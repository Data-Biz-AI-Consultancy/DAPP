"""Local DuckDB official UI against the private lake (compose sidecar)."""

from __future__ import annotations

import logging
import os
import re
import socket
import sys
import threading
import time
from pathlib import PurePosixPath
from typing import Any

from src.lake.service import _duck_endpoint, _sql_escape
from src.utils import lake_s3
from src.utils.lake_s3 import LakeS3Settings

logger = logging.getLogger(__name__)

_PROXY_LISTEN_HOST = "0.0.0.0"
# DuckDB's ui extension typically binds IPv6 loopback ([::1]). Prefer it; only fall
# back to IPv4 when the UI listens on a *different* port than the publish proxy
# (otherwise 127.0.0.1 hits this process and thread-bombs the proxy).
_UI_UPSTREAM_IPV6 = "::1"
_UI_UPSTREAM_IPV4 = "127.0.0.1"

# DuckDB cannot ATTACH an S3 bucket; open a local catalog file as the *primary*
# database (named ``dapp_private`` etc.) so the UI is not cluttered with empty
# ``memory`` / helper schemas.
_BUCKET_CATALOG_DIR = "/tmp"
_BUCKET_VIEW_LIMIT = 200
_LAKE_ZONES = ("warehouse", "hermes", "raw")
_IDENT_RE = re.compile(r"[^a-zA-Z0-9_]+")
_TABULAR_READERS: dict[str, str] = {
    ".csv": "read_csv_auto",
    ".tsv": "read_csv_auto",
    ".parquet": "read_parquet",
    ".json": "read_json_auto",
    ".jsonl": "read_json_auto",
    ".ndjson": "read_json_auto",
}


class LakeUiConfigurationError(RuntimeError):
    """Raised when lake env or DuckDB UI bootstrap fails."""


def parse_port(env_name: str, default: int) -> int:
    raw = (os.getenv(env_name) or "").strip()
    if not raw:
        return default
    try:
        port = int(raw)
    except ValueError as exc:
        raise LakeUiConfigurationError(
            f"{env_name} must be an integer port, got {raw!r}"
        ) from exc
    if port < 1 or port > 65535:
        raise LakeUiConfigurationError(f"{env_name} must be between 1 and 65535")
    return port


def require_lake_env() -> LakeS3Settings:
    if not lake_s3.lake_configured():
        raise LakeUiConfigurationError(
            "Private lake S3 is not configured "
            "(set LAKE_S3_ENDPOINT, LAKE_S3_ACCESS_KEY, "
            "LAKE_S3_SECRET_KEY, LAKE_S3_BUCKET)"
        )
    return lake_s3.get_lake_settings()


def configure_lake_s3_connection(con: Any, settings: LakeS3Settings) -> None:
    """Wire lake S3 for all UI notebook connections.

    Session ``SET s3_*`` only applies to the bootstrap connection. The DuckDB UI
    opens new connections for notebooks, so credentials must be a temporary
    ``CREATE SECRET`` on the shared in-memory database (visible instance-wide).
    """
    con.execute("INSTALL httpfs; LOAD httpfs;")
    try:
        con.execute("INSTALL iceberg; LOAD iceberg;")
    except Exception:
        logger.info("DuckDB iceberg extension unavailable; S3/parquet still works")

    endpoint = _sql_escape(_duck_endpoint(settings.endpoint))
    url_style = "path" if settings.path_style else "vhost"
    use_ssl = "true" if settings.endpoint.startswith("https") else "false"
    bucket = _sql_escape(settings.bucket)
    # SCOPE so the secret wins for this lake bucket only.
    con.execute(
        f"""
        CREATE OR REPLACE SECRET dapp_lake (
            TYPE s3,
            KEY_ID '{_sql_escape(settings.access_key)}',
            SECRET '{_sql_escape(settings.secret_key)}',
            REGION '{_sql_escape(settings.region)}',
            ENDPOINT '{endpoint}',
            URL_STYLE '{url_style}',
            USE_SSL {use_ssl},
            SCOPE 's3://{bucket}/'
        );
        """
    )
    # Also set on this connection for any bootstrap probes.
    con.execute(f"SET s3_endpoint='{endpoint}';")
    con.execute(f"SET s3_access_key_id='{_sql_escape(settings.access_key)}';")
    con.execute(f"SET s3_secret_access_key='{_sql_escape(settings.secret_key)}';")
    con.execute(f"SET s3_region='{_sql_escape(settings.region)}';")
    con.execute(f"SET s3_url_style='{url_style}';")
    con.execute(f"SET s3_use_ssl={use_ssl};")


def lake_database_name(bucket: str) -> str:
    """DuckDB catalog name for ``LAKE_S3_BUCKET`` (e.g. ``dapp-private`` → ``dapp_private``)."""
    return _safe_ident(bucket)


def lake_catalog_path(settings: LakeS3Settings) -> str:
    """Filesystem path for the primary DuckDB catalog opened by the UI."""
    override = (
        os.getenv("DAPP_DUCKDB_BUCKET_CATALOG", "").strip()
        or os.getenv("DAPP_DUCKDB_RAW_CATALOG", "").strip()
    )
    if override:
        return override
    return f"{_BUCKET_CATALOG_DIR}/{lake_database_name(settings.bucket)}.duckdb"


def _safe_ident(part: str) -> str:
    cleaned = _IDENT_RE.sub("_", (part or "").strip()).strip("_").lower()
    if not cleaned:
        return "x"
    if cleaned[0].isdigit():
        return f"f_{cleaned}"
    return cleaned


def _bucket_relative_key(file_uri: str, bucket: str) -> str | None:
    prefix = f"s3://{bucket}/"
    if not file_uri.startswith(prefix):
        return None
    return file_uri[len(prefix) :]


# Back-compat alias used by older tests / callers.
def _raw_relative_key(file_uri: str, bucket: str) -> str | None:
    rel = _bucket_relative_key(file_uri, bucket)
    if rel is None or not rel.startswith("raw/"):
        return None
    return rel[len("raw/") :]


def materialize_lake_bucket_catalog(con: Any, settings: LakeS3Settings) -> int:
    """Populate the *current* DuckDB database with lake zone schemas/views.

    Call after opening ``lake_catalog_path(settings)`` as the primary database so
    the UI shows ``dapp_private`` (not an extra ``memory`` attach).
    """
    bucket = settings.bucket
    for zone in _LAKE_ZONES:
        con.execute(f"CREATE SCHEMA IF NOT EXISTS {zone}")
        con.execute(
            f"""
            CREATE OR REPLACE VIEW {zone}.objects AS
            SELECT * FROM glob('s3://{_sql_escape(bucket)}/{zone}/**');
            """
        )

    try:
        files = [
            row[0]
            for row in con.execute(
                f"SELECT file FROM glob('s3://{_sql_escape(bucket)}/**')"
            ).fetchall()
        ]
    except Exception as exc:  # noqa: BLE001
        logger.warning(
            "glob s3://%s/** failed (%s); objects views may be empty",
            bucket,
            type(exc).__name__,
        )
        files = []

    created = 0
    for file_uri in files:
        if created >= _BUCKET_VIEW_LIMIT:
            logger.warning(
                "bucket view limit (%s) reached; remaining keys only in *.objects",
                _BUCKET_VIEW_LIMIT,
            )
            break
        rel = _bucket_relative_key(str(file_uri), bucket)
        if not rel:
            continue
        path = PurePosixPath(rel)
        reader = _TABULAR_READERS.get(path.suffix.lower())
        if not reader:
            continue
        parts = list(path.parts)
        if not parts:
            continue
        zone = _safe_ident(parts[0])
        rest = [_safe_ident(p) for p in parts[1:-1]]
        view_name = _safe_ident(path.stem)
        if rest:
            view_name = _safe_ident("_".join(rest + [path.stem]))
        con.execute(f"CREATE SCHEMA IF NOT EXISTS {zone}")
        qualified = f"{zone}.{view_name}"
        try:
            con.execute(
                f"""
                CREATE OR REPLACE VIEW {qualified} AS
                SELECT * FROM {reader}('{_sql_escape(str(file_uri))}');
                """
            )
            created += 1
        except Exception as exc:  # noqa: BLE001
            logger.warning(
                "Skip bucket view for %s (%s)", rel, type(exc).__name__
            )

    logger.info(
        "Lake catalog ready with %s tabular view(s) over s3://%s/ (zones=%s)",
        created,
        bucket,
        ",".join(_LAKE_ZONES),
    )
    return created


def attach_lake_bucket(con: Any, settings: LakeS3Settings) -> int:
    """Deprecated alias for ``materialize_lake_bucket_catalog``."""
    return materialize_lake_bucket_catalog(con, settings)


def attach_raw_zone(con: Any, settings: LakeS3Settings) -> int:
    """Deprecated alias — materializes the whole lake bucket catalog."""
    return materialize_lake_bucket_catalog(con, settings)


def seed_demo_raw_object(settings: LakeS3Settings) -> None:
    """Best-effort put of ``raw/samples/demo.csv`` so the UI has something to query."""
    try:
        from src.lake import service as lake_service

        lake_service.put_raw_object(
            key="samples/demo.csv",
            body=b"id,name\n1,alpha\n2,beta\n",
            content_type="text/csv",
        )
        logger.info(
            "Seeded s3://%s/raw/samples/demo.csv for DuckDB UI demos",
            settings.bucket,
        )
    except Exception as exc:  # noqa: BLE001
        logger.warning(
            "Could not seed demo CSV (%s); lake queries still work if objects exist",
            type(exc).__name__,
        )


def _pipe(src: socket.socket, dst: socket.socket) -> None:
    """Copy bytes src→dst; on EOF only half-close dst write (keep SSE alive)."""
    try:
        while True:
            chunk = src.recv(65_536)
            if not chunk:
                break
            dst.sendall(chunk)
    except OSError:
        pass
    finally:
        try:
            dst.shutdown(socket.SHUT_WR)
        except OSError:
            pass


def _tune_socket(sock: socket.socket) -> None:
    try:
        sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
    except OSError:
        pass
    # Streaming (/localEvents) must not inherit short connect timeouts.
    try:
        sock.settimeout(None)
    except OSError:
        pass


def ui_upstream_hosts(*, listen_port: int, target_port: int) -> tuple[str, ...]:
    """Hosts to try for the DuckDB UI process.

    When the publish proxy and UI share a port, only ``::1`` is safe: IPv4
    ``127.0.0.1`` is owned by the proxy itself.
    """
    if listen_port == target_port:
        return (_UI_UPSTREAM_IPV6,)
    return (_UI_UPSTREAM_IPV6, _UI_UPSTREAM_IPV4)


def connect_ui_upstream(
    port: int,
    *,
    timeout: float = 2.0,
    hosts: tuple[str, ...] | None = None,
) -> socket.socket:
    """Connect to DuckDB UI on loopback (prefer IPv6 — default bind for ``ui``)."""
    candidates = hosts or (_UI_UPSTREAM_IPV6, _UI_UPSTREAM_IPV4)
    errors: list[str] = []
    for host in candidates:
        try:
            sock = socket.create_connection((host, port), timeout=timeout)
            _tune_socket(sock)
            return sock
        except OSError as exc:
            errors.append(f"{host}:{port} ({type(exc).__name__})")
    raise OSError(
        "DuckDB UI upstream unavailable on "
        + ", ".join(errors)
    )


def _proxy_one(
    client_sock: socket.socket,
    *,
    target_port: int,
    target_host: str | None,
    upstream_hosts: tuple[str, ...],
) -> None:
    _tune_socket(client_sock)
    try:
        if target_host:
            upstream = socket.create_connection((target_host, target_port), timeout=2.0)
            _tune_socket(upstream)
        else:
            upstream = connect_ui_upstream(
                target_port, hosts=upstream_hosts
            )
    except OSError as exc:
        try:
            client_sock.close()
        except OSError:
            pass
        logger.warning("Proxy upstream connect failed: %s", type(exc).__name__)
        return

    t_c2u = threading.Thread(
        target=_pipe, args=(client_sock, upstream), daemon=True
    )
    t_u2c = threading.Thread(
        target=_pipe, args=(upstream, client_sock), daemon=True
    )
    t_c2u.start()
    t_u2c.start()
    t_c2u.join()
    t_u2c.join()
    for sock in (client_sock, upstream):
        try:
            sock.close()
        except OSError:
            pass


def run_tcp_proxy(
    *,
    listen_host: str,
    listen_port: int,
    target_port: int,
    target_host: str | None = None,
    stop_event: threading.Event | None = None,
) -> None:
    """Forward TCP connections (Docker publish → DuckDB UI on localhost)."""
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    upstream_hosts = ui_upstream_hosts(
        listen_port=listen_port, target_port=target_port
    )
    try:
        server.bind((listen_host, listen_port))
        server.listen(128)
        upstream_desc = (
            f"{target_host}:{target_port}"
            if target_host
            else f"{list(upstream_hosts)}:{target_port}"
        )
        logger.info(
            "TCP proxy listening on %s:%s → %s",
            listen_host,
            listen_port,
            upstream_desc,
        )
        while stop_event is None or not stop_event.is_set():
            server.settimeout(1.0)
            try:
                client_sock, _addr = server.accept()
            except socket.timeout:
                continue
            try:
                threading.Thread(
                    target=_proxy_one,
                    kwargs={
                        "client_sock": client_sock,
                        "target_port": target_port,
                        "target_host": target_host,
                        "upstream_hosts": upstream_hosts,
                    },
                    daemon=True,
                ).start()
            except RuntimeError as exc:
                # Under connection storms, refuse rather than killing the listener.
                logger.warning("Proxy could not start client thread: %s", exc)
                try:
                    client_sock.close()
                except OSError:
                    pass
    finally:
        server.close()


def log_example_sql(bucket: str) -> None:
    logger.info(
        "DuckDB UI ready — example: SELECT * FROM raw.objects; "
        "SELECT * FROM raw.samples_demo; "
        "(or read_parquet('s3://%s/raw/**/*.parquet'))",
        bucket,
    )


def prepare_catalog_file(settings: LakeS3Settings) -> str:
    """Reset and return the primary catalog path for this lake bucket."""
    catalog_path = lake_catalog_path(settings)
    try:
        if os.path.exists(catalog_path):
            os.remove(catalog_path)
    except OSError as exc:
        logger.warning("Could not reset catalog file %s: %s", catalog_path, exc)
    return catalog_path


def bootstrap_duckdb_ui(
    con: Any,
    *,
    settings: LakeS3Settings,
    internal_port: int,
) -> None:
    configure_lake_s3_connection(con, settings)
    seed_demo_raw_object(settings)
    materialize_lake_bucket_catalog(con, settings)
    try:
        con.execute("INSTALL ui; LOAD ui;")
    except Exception as exc:
        raise LakeUiConfigurationError(
            f"DuckDB ui extension unavailable ({type(exc).__name__})"
        ) from exc
    con.execute(f"SET ui_local_port={internal_port};")
    con.execute("CALL start_ui_server();")


def main() -> int:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    try:
        settings = require_lake_env()
    except LakeUiConfigurationError as exc:
        logger.error("%s", exc)
        return 1

    # Browser URL port must match ui_local_port: DuckDB checks Referer against
    # http://localhost:<ui_local_port>/ for /localToken. Use one port for both
    # the IPv4 Docker publish proxy (0.0.0.0) and the UI on loopback ([::1]).
    public_port = parse_port("DAPP_DUCKDB_UI_PORT", 4213)
    internal_port = parse_port("DAPP_DUCKDB_UI_INTERNAL_PORT", public_port)

    proxy_stop = threading.Event()
    proxy_thread = threading.Thread(
        target=run_tcp_proxy,
        kwargs={
            "listen_host": _PROXY_LISTEN_HOST,
            "listen_port": public_port,
            "target_port": internal_port,
            "stop_event": proxy_stop,
        },
        daemon=True,
        name="duckdb-ui-proxy",
    )
    proxy_thread.start()

    try:
        import duckdb
    except ImportError:
        logger.error("duckdb is required for the DuckDB UI sidecar")
        return 1

    # Open the lake catalog file as the primary DB (avoids a spare ``memory`` DB
    # plus helper schemas). Filename stem becomes the UI database name.
    catalog_path = prepare_catalog_file(settings)
    con = duckdb.connect(database=catalog_path)
    try:
        bootstrap_duckdb_ui(
            con, settings=settings, internal_port=internal_port
        )
        # Confirm the UI accepted connections before advertising ready.
        # start_ui_server() can return before the loopback listener is accept()-ready.
        ready_hosts = ui_upstream_hosts(
            listen_port=public_port, target_port=internal_port
        )
        deadline = time.time() + 60.0
        while True:
            try:
                with connect_ui_upstream(internal_port, hosts=ready_hosts):
                    break
            except OSError:
                if time.time() >= deadline:
                    raise
                time.sleep(0.25)
        logger.info(
            "DuckDB UI on loopback:%s (published via 0.0.0.0:%s); "
            "lake endpoint=%s bucket=%s — open http://localhost:%s",
            internal_port,
            public_port,
            settings.endpoint,
            settings.bucket,
            public_port,
        )
        log_example_sql(settings.bucket)
        threading.Event().wait()
    except LakeUiConfigurationError as exc:
        logger.error("%s", exc)
        return 1
    except KeyboardInterrupt:
        logger.info("Shutting down DuckDB UI")
        proxy_stop.set()
        return 0
    finally:
        proxy_stop.set()
        con.close()

    return 0


if __name__ == "__main__":
    sys.exit(main())