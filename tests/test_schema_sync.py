"""schema_sync helper — mocked engine/pipeline."""

from unittest.mock import MagicMock, patch

from src.olap.data_ingestion import schema_sync


def test_sync_schema_to_motherduck_builds_resources():
    fake_engine = MagicMock()
    fake_pipeline = MagicMock()
    fake_pipeline.run.return_value = "load-info"

    with patch.object(schema_sync, "get_source_db_engine", return_value=fake_engine):
        with patch.object(
            schema_sync, "create_motherduck_pipeline", return_value=fake_pipeline
        ) as mk_pipe:
            with patch.object(schema_sync, "setup_logging", return_value=MagicMock()):
                schema_sync.sync_schema_to_motherduck(
                    schema="s_reddit",
                    pipeline_name="reddit_ingestion",
                    tables={"posts": "id", "comments": "id"},
                )

    mk_pipe.assert_called_once_with(
        pipeline_name="reddit_ingestion", dataset_name="s_reddit"
    )
    assert fake_pipeline.run.call_count == 1
    resources = fake_pipeline.run.call_args.args[0]
    assert len(resources) == 2
