"""src.utils.lake_s3 helpers."""

from unittest.mock import MagicMock, patch

import pytest

from src.utils import lake_s3 as lake


@pytest.fixture(autouse=True)
def _clear_client_cache():
    lake.clear_lake_s3_cache()
    yield
    lake.clear_lake_s3_cache()


def _set_lake_env(monkeypatch):
    monkeypatch.setenv("LAKE_S3_ENDPOINT", "http://dapp-seaweed:9000")
    monkeypatch.setenv("LAKE_S3_ACCESS_KEY", "ak")
    monkeypatch.setenv("LAKE_S3_SECRET_KEY", "sk")
    monkeypatch.setenv("LAKE_S3_BUCKET", "dapp-private")
    monkeypatch.setenv("LAKE_S3_REGION", "us-east-1")
    monkeypatch.setenv("LAKE_S3_PATH_STYLE", "true")


def test_lake_configured_false(monkeypatch):
    monkeypatch.delenv("LAKE_S3_ENDPOINT", raising=False)
    monkeypatch.delenv("LAKE_S3_ACCESS_KEY", raising=False)
    monkeypatch.delenv("LAKE_S3_SECRET_KEY", raising=False)
    monkeypatch.delenv("LAKE_S3_BUCKET", raising=False)
    assert lake.lake_configured() is False
    with pytest.raises(lake.LakeNotConfiguredError):
        lake.get_lake_settings()


def test_get_lake_settings_ok(monkeypatch):
    _set_lake_env(monkeypatch)
    monkeypatch.setenv("LAKE_S3_ENDPOINT", "http://dapp-seaweed:9000/")
    cfg = lake.get_lake_s3_config()
    assert cfg.endpoint == "http://dapp-seaweed:9000"
    assert cfg.bucket == "dapp-private"
    assert cfg.path_style is True
    assert lake.get_bucket_name() == "dapp-private"


def test_config_public_dict_omits_secrets(monkeypatch):
    _set_lake_env(monkeypatch)
    monkeypatch.setenv("LAKE_S3_ACCESS_KEY", "ak-secret")
    monkeypatch.setenv("LAKE_S3_SECRET_KEY", "sk-secret")
    monkeypatch.setenv("SKILLS_BACKEND", "local")
    monkeypatch.delenv("HERMES_INSTANCE_ID", raising=False)
    public = lake.config_public_dict()
    blob = str(public)
    assert "ak-secret" not in blob
    assert "sk-secret" not in blob
    assert public["bucket"] == "dapp-private"
    assert public["hermes_instance_id"] == "default"
    assert public["skills_prefix"] == "hermes/default/skills/"


def test_get_skills_backend(monkeypatch):
    monkeypatch.setenv("SKILLS_BACKEND", "s3")
    assert lake.get_skills_backend() == "s3"
    monkeypatch.setenv("SKILLS_BACKEND", "bogus")
    with pytest.raises(RuntimeError, match="SKILLS_BACKEND"):
        lake.get_skills_backend()


def test_zone_prefixes(monkeypatch):
    monkeypatch.delenv("HERMES_INSTANCE_ID", raising=False)
    assert lake.warehouse_prefix() == "warehouse/"
    assert lake.warehouse_prefix("db", "t") == "warehouse/db/t/"
    assert lake.raw_prefix("landing") == "raw/landing/"
    assert lake.get_hermes_instance_id() == "default"
    assert lake.skills_prefix() == "hermes/default/skills/"
    assert lake.skills_prefix("demo") == "hermes/default/skills/demo/"
    # Skills must nest under Hermes — never a sibling top-level skills/ zone.
    assert lake.skills_prefix().startswith("hermes/")
    assert not lake.skills_prefix().startswith("skills/")
    assert lake.hermes_prefix("i1", "backups") == "hermes/i1/backups/"
    assert lake.hermes_prefix("i1", "skills", "demo") == "hermes/i1/skills/demo/"
    assert lake.PREFIX_WAREHOUSE == "warehouse/"
    assert lake.PREFIX_HERMES == "hermes/"
    assert lake.PREFIX_RAW == "raw/"
    assert not hasattr(lake, "PREFIX_SKILLS")
    assert "skills" in lake.HERMES_KINDS
    with pytest.raises(ValueError, match="instance_id"):
        lake.hermes_prefix("")
    with pytest.raises(ValueError, match="kind"):
        lake.hermes_prefix("i1", "nope")


def test_skills_prefix_respects_hermes_instance_id(monkeypatch):
    monkeypatch.setenv("HERMES_INSTANCE_ID", "la-passione")
    assert lake.get_hermes_instance_id() == "la-passione"
    assert lake.skills_prefix("demo") == "hermes/la-passione/skills/demo/"


def test_get_s3_client_uses_boto3(monkeypatch):
    _set_lake_env(monkeypatch)
    fake_client = MagicMock()
    with patch("boto3.client", return_value=fake_client) as mocked:
        client = lake.get_lake_s3_client()
    assert client is fake_client
    mocked.assert_called_once()
    kwargs = mocked.call_args.kwargs
    assert kwargs["endpoint_url"] == "http://dapp-seaweed:9000"
    assert kwargs["aws_access_key_id"] == "ak"
    assert kwargs["aws_secret_access_key"] == "sk"


def test_put_get_delete_bytes(monkeypatch):
    _set_lake_env(monkeypatch)
    fake = MagicMock()
    body = MagicMock()
    body.read.return_value = b"hello"
    fake.get_object.return_value = {"Body": body}
    fake.head_bucket.return_value = {}
    with patch.object(lake, "get_s3_client", return_value=fake):
        assert lake.put_bytes("raw/x.bin", b"hello") == "raw/x.bin"
        data, meta = lake.get_bytes("raw/x.bin")
        assert data == b"hello"
        assert meta["key"] == "raw/x.bin"
        assert meta["content_length"] == 5 or meta.get("content_length") is None
        lake.delete_key("raw/x.bin")
    fake.put_object.assert_called_once()
    fake.delete_object.assert_called_once()


def test_utils_package_reexports_lake():
    from src import utils

    assert callable(utils.get_lake_s3_client)
    assert callable(utils.get_s3_client)
    assert callable(utils.get_bucket_name)
    assert callable(utils.warehouse_prefix)
    assert callable(utils.hermes_prefix)
