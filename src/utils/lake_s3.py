"""S3-compatible private lake client (SeaweedFS locally, R2 via LAKE_S3_*).

Never log access keys, secret keys, or full credential objects.
``warehouse/`` keys are path conventions for the Iceberg extension zone.
"""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass
from functools import lru_cache
from typing import Any, Optional

logger = logging.getLogger(__name__)

# Object-layout prefixes (s3://$LAKE_S3_BUCKET/...)
# Zones: warehouse/ | hermes/{instance_id}/… | raw/
# Live skills are a Hermes subset: hermes/{instance}/skills/ — not a top-level skills/ zone.
# Other Hermes planes: config/, state/, ontology/, memories/, backups/.
PREFIX_WAREHOUSE = "warehouse/"
PREFIX_HERMES = "hermes/"
PREFIX_RAW = "raw/"
# Live Hermes subsets + park-only backup uploads.
HERMES_KINDS = frozenset(
    {"backups", "memories", "skills", "config", "state", "ontology"}
)
DEFAULT_HERMES_INSTANCE_ID = "default"


class LakeS3Error(RuntimeError):
    """Base error for lake S3 operations."""


class LakeNotConfiguredError(LakeS3Error):
    """Raised when LAKE_S3_* is incomplete — callers map this to HTTP 503."""


# Aliases expected by src.lake.service / tests
LakeS3NotConfiguredError = LakeNotConfiguredError


class LakeObjectNotFoundError(LakeS3Error):
    """Requested object key does not exist."""

    def __init__(self, key: str) -> None:
        super().__init__(f"Object not found: {key}")
        self.key = key


@dataclass(frozen=True)
class LakeS3Settings:
    endpoint: str
    access_key: str
    secret_key: str
    bucket: str
    region: str
    path_style: bool


# Alias
LakeS3Config = LakeS3Settings


@dataclass
class LakeObjectMeta:
    """Lightweight object metadata returned by put/list/get helpers."""

    key: str
    size: Optional[int] = None
    etag: Optional[str] = None
    content_type: Optional[str] = None
    last_modified: Optional[str] = None
    metadata: Optional[dict[str, str]] = None


def lake_configured() -> bool:
    """True when the minimum LAKE_S3_* set is present (non-empty)."""
    required = (
        "LAKE_S3_ENDPOINT",
        "LAKE_S3_ACCESS_KEY",
        "LAKE_S3_SECRET_KEY",
        "LAKE_S3_BUCKET",
    )
    return all(os.getenv(name, "").strip() for name in required)


lake_s3_configured = lake_configured


def get_lake_settings() -> LakeS3Settings:
    """Load lake settings or raise LakeNotConfiguredError."""
    if not lake_configured():
        raise LakeNotConfiguredError(
            "Private lake is not configured (set LAKE_S3_ENDPOINT, "
            "LAKE_S3_ACCESS_KEY, LAKE_S3_SECRET_KEY, LAKE_S3_BUCKET)"
        )
    endpoint = os.getenv("LAKE_S3_ENDPOINT", "").strip().rstrip("/")
    access_key = os.getenv("LAKE_S3_ACCESS_KEY", "").strip()
    secret_key = os.getenv("LAKE_S3_SECRET_KEY", "").strip()
    bucket = os.getenv("LAKE_S3_BUCKET", "").strip()
    region = os.getenv("LAKE_S3_REGION", "us-east-1").strip() or "us-east-1"
    path_style_raw = os.getenv("LAKE_S3_PATH_STYLE", "true").strip().lower()
    path_style = path_style_raw in {"1", "true", "yes", "on"}
    return LakeS3Settings(
        endpoint=endpoint,
        access_key=access_key,
        secret_key=secret_key,
        bucket=bucket,
        region=region,
        path_style=path_style,
    )


get_lake_s3_config = get_lake_settings


def get_bucket_name() -> str:
    """Return configured ``LAKE_S3_BUCKET`` (raises if lake not configured)."""
    return get_lake_settings().bucket


get_lake_s3_bucket = get_bucket_name


def get_skills_backend() -> str:
    """Return ``SKILLS_BACKEND`` normalized to ``local`` or ``s3`` (default s3)."""
    raw = (os.getenv("SKILLS_BACKEND") or "s3").strip().lower()
    if raw not in {"local", "s3"}:
        raise RuntimeError(f"SKILLS_BACKEND must be 'local' or 's3', got {raw!r}")
    return raw


def get_hermes_instance_id() -> str:
    """Hermes instance id for lake paths (``HERMES_INSTANCE_ID``, default ``default``)."""
    raw = (os.getenv("HERMES_INSTANCE_ID") or DEFAULT_HERMES_INSTANCE_ID).strip().strip(
        "/"
    )
    return raw or DEFAULT_HERMES_INSTANCE_ID


def lakekeeper_url() -> Optional[str]:
    """Optional Iceberg REST catalog URL (Lakekeeper). Empty → None."""
    raw = os.getenv("LAKEKEEPER_URL", "").strip().rstrip("/")
    return raw or None


def _norm_prefix(*parts: str) -> str:
    cleaned = [p.strip("/").strip() for p in parts if p and p.strip("/").strip()]
    if not cleaned:
        return ""
    return "/".join(cleaned) + "/"


def warehouse_prefix(*extra: str) -> str:
    """Iceberg warehouse zone: ``warehouse/`` (+ optional subpaths)."""
    return _norm_prefix("warehouse", *extra)


def raw_prefix(*extra: str) -> str:
    """Landing / raw zone: ``raw/`` (+ optional subpaths)."""
    return _norm_prefix("raw", *extra)


def hermes_prefix(instance_id: str, kind: str = "", *extra: str) -> str:
    """Hermes agent support: ``hermes/{instance_id}/{kind}/…``.

    ``kind`` is one of backups|memories|skills|config|state (or empty).
    """
    instance = (instance_id or "").strip().strip("/")
    if not instance:
        raise ValueError("instance_id is required for hermes_prefix")
    kind_norm = (kind or "").strip().strip("/")
    if kind_norm and kind_norm not in HERMES_KINDS:
        raise ValueError(
            f"hermes kind must be one of {sorted(HERMES_KINDS)}, got {kind_norm!r}"
        )
    return _norm_prefix("hermes", instance, kind_norm, *extra)


def skills_prefix(name: str = "", *extra: str) -> str:
    """Live SkillsStore under Hermes: ``hermes/{instance}/skills/[{name}/…]``.

    Skills are a Hermes subset — not a sibling top-level ``skills/`` zone.
    Instance comes from ``HERMES_INSTANCE_ID`` (default ``default``).
    """
    return hermes_prefix(get_hermes_instance_id(), "skills", name, *extra)


@lru_cache(maxsize=1)
def get_s3_client():
    """Cached boto3 S3 client for the configured lake endpoint."""
    settings = get_lake_settings()
    try:
        import boto3
        from botocore.config import Config
    except ImportError as exc:
        raise LakeNotConfiguredError(
            "boto3 is required for the private lake (install boto3)"
        ) from exc

    config = Config(
        s3={"addressing_style": "path" if settings.path_style else "virtual"},
        signature_version="s3v4",
    )
    # Log endpoint + bucket only — never credentials.
    logger.info(
        "Creating lake S3 client endpoint=%s bucket=%s path_style=%s region=%s",
        settings.endpoint,
        settings.bucket,
        settings.path_style,
        settings.region,
    )
    return boto3.client(
        "s3",
        endpoint_url=settings.endpoint,
        aws_access_key_id=settings.access_key,
        aws_secret_access_key=settings.secret_key,
        region_name=settings.region,
        config=config,
    )


get_lake_s3_client = get_s3_client


def clear_lake_s3_cache() -> None:
    """Drop cached client (tests that change LAKE_S3_*)."""
    get_s3_client.cache_clear()


def ensure_bucket() -> str:
    """Create the lake bucket if missing; return bucket name."""
    settings = get_lake_settings()
    client = get_s3_client()
    try:
        client.head_bucket(Bucket=settings.bucket)
    except Exception:
        logger.info("Creating lake bucket %s", settings.bucket)
        params: dict[str, Any] = {"Bucket": settings.bucket}
        if settings.region and settings.region != "us-east-1":
            params["CreateBucketConfiguration"] = {
                "LocationConstraint": settings.region
            }
        try:
            client.create_bucket(**params)
        except Exception as exc:
            try:
                client.head_bucket(Bucket=settings.bucket)
            except Exception:
                raise LakeNotConfiguredError(
                    f"Cannot ensure lake bucket '{settings.bucket}'"
                ) from exc
    return settings.bucket


def put_bytes(
    key: str,
    body: bytes,
    *,
    content_type: Optional[str] = "application/octet-stream",
    metadata: Optional[dict[str, str]] = None,
) -> str:
    """Put an object; return the key. Ensures bucket exists."""
    _assert_safe_key(key)
    bucket = ensure_bucket()
    client = get_s3_client()
    extra: dict[str, Any] = {
        "Bucket": bucket,
        "Key": key,
        "Body": body,
        "ContentType": content_type or "application/octet-stream",
    }
    if metadata:
        extra["Metadata"] = {str(k): str(v) for k, v in metadata.items()}
    client.put_object(**extra)
    logger.info("lake put key=%s bytes=%s", key, len(body))
    return key


def get_bytes(key: str) -> tuple[bytes, dict[str, Any]]:
    """Fetch object bytes and a small metadata dict."""
    _assert_safe_key(key)
    settings = get_lake_settings()
    client = get_s3_client()
    try:
        resp = client.get_object(Bucket=settings.bucket, Key=key)
    except Exception as exc:
        raise LakeObjectNotFoundError(key) from exc
    body = resp["Body"].read()
    meta = {
        "key": key,
        "content_type": resp.get("ContentType"),
        "content_length": resp.get("ContentLength", len(body)),
        "etag": (resp.get("ETag") or "").strip('"') or None,
        "last_modified": (
            resp["LastModified"].isoformat() if resp.get("LastModified") else None
        ),
        "metadata": dict(resp.get("Metadata") or {}),
    }
    return body, meta


def list_keys(
    prefix: str,
    *,
    max_keys: int = 1000,
    continuation_token: Optional[str] = None,
    delimiter: Optional[str] = None,
) -> dict[str, Any]:
    """List object keys under prefix (paginated dict form)."""
    _assert_safe_prefix(prefix)
    settings = get_lake_settings()
    client = get_s3_client()
    kwargs: dict[str, Any] = {
        "Bucket": settings.bucket,
        "Prefix": prefix,
        "MaxKeys": max(1, min(int(max_keys), 1000)),
    }
    if continuation_token:
        kwargs["ContinuationToken"] = continuation_token
    if delimiter:
        kwargs["Delimiter"] = delimiter
    resp = client.list_objects_v2(**kwargs)
    objects = [
        {
            "key": item["Key"],
            "size": item.get("Size"),
            "etag": (item.get("ETag") or "").strip('"') or None,
            "last_modified": (
                item["LastModified"].isoformat()
                if item.get("LastModified")
                else None
            ),
        }
        for item in resp.get("Contents") or []
    ]
    return {
        "objects": objects,
        "prefix": prefix,
        "is_truncated": bool(resp.get("IsTruncated")),
        "next_continuation_token": resp.get("NextContinuationToken"),
        "common_prefixes": [
            item.get("Prefix") for item in (resp.get("CommonPrefixes") or [])
        ],
    }


def delete_key(key: str) -> None:
    """Delete one object key."""
    _assert_safe_key(key)
    settings = get_lake_settings()
    client = get_s3_client()
    client.delete_object(Bucket=settings.bucket, Key=key)
    logger.info("lake delete key=%s", key)


def delete_keys(keys: list[str]) -> None:
    """Batch-delete object keys (best-effort chunks of 1000)."""
    if not keys:
        return
    settings = get_lake_settings()
    client = get_s3_client()
    for i in range(0, len(keys), 1000):
        chunk = keys[i : i + 1000]
        for key in chunk:
            _assert_safe_key(key)
        client.delete_objects(
            Bucket=settings.bucket,
            Delete={"Objects": [{"Key": k} for k in chunk], "Quiet": True},
        )


def head_key(key: str) -> Optional[dict[str, Any]]:
    """Return head metadata dict or None if missing."""
    _assert_safe_key(key)
    settings = get_lake_settings()
    client = get_s3_client()
    try:
        resp = client.head_object(Bucket=settings.bucket, Key=key)
    except Exception:
        return None
    return {
        "key": key,
        "content_length": resp.get("ContentLength"),
        "etag": (resp.get("ETag") or "").strip('"') or None,
        "content_type": resp.get("ContentType"),
        "last_modified": (
            resp["LastModified"].isoformat() if resp.get("LastModified") else None
        ),
        "metadata": dict(resp.get("Metadata") or {}),
    }


def config_public_dict() -> dict[str, Any]:
    """Safe config snapshot for diagnostics (no secrets)."""
    settings = get_lake_settings()
    return {
        "endpoint": settings.endpoint,
        "bucket": settings.bucket,
        "region": settings.region,
        "path_style": settings.path_style,
        "lakekeeper_url": lakekeeper_url(),
        "skills_backend": get_skills_backend(),
        "hermes_instance_id": get_hermes_instance_id(),
        "skills_prefix": skills_prefix(),
    }


def _assert_safe_key(key: str) -> None:
    if not key or key.startswith("/") or "\\" in key or ".." in key.split("/"):
        raise ValueError(f"Invalid lake object key: {key!r}")
    if key.startswith("s3://"):
        raise ValueError("Pass bucket-relative keys, not s3:// URIs")


def _assert_safe_prefix(prefix: str) -> None:
    if prefix.startswith("/") or "\\" in prefix or ".." in prefix.split("/"):
        raise ValueError(f"Invalid lake prefix: {prefix!r}")
