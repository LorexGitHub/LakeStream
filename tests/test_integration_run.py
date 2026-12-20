import pathlib

import pytest
import run as integration


@pytest.fixture
def calls(monkeypatch):
    log = []
    monkeypatch.setattr(integration, "databricks", lambda *args, **_: log.append(args))
    return log


def test_fixtures_upload_in_name_order_with_folders_made_first(calls):
    integration.upload_fixtures()
    assert [c[1] for c in calls[:2]] == ["mkdirs", "mkdirs"]
    targets = [c[3].removeprefix(integration.VOLUME + "/") for c in calls[2:]]
    assert targets == sorted(targets)
    assert "transactions/fixture_week_1.csv" in targets
    assert "stores.csv" in targets
    assert all(c[:2] == ("fs", "cp") and c[-1] == "--overwrite" for c in calls[2:])


def test_deploy_then_upload_then_full_refresh_run(calls):
    integration.deploy_and_run_pipeline()
    assert calls[0] == ("bundle", "deploy", "-t", "test")
    assert calls[-1] == ("bundle", "run", "lakestream_pulse", "-t", "test", "--full-refresh-all")


def test_failures_reports_only_files_that_return_rows(monkeypatch, tmp_path):
    (tmp_path / "a.sql").write_text("pass")
    (tmp_path / "b.sql").write_text("fail")
    seen = []

    def run_sql(warehouse, statement, **context):
        seen.append((statement, context))
        return [["bad"]] if statement == "fail" else []

    monkeypatch.setattr(integration, "run_sql", run_sql)
    files = sorted(tmp_path.glob("*.sql"))
    assert integration.failures("w", files) == {"b.sql": [["bad"]]}
    assert seen[0][1] == {"catalog": "workspace", "schema": "lakestream_test"}


def test_health_view_is_created_in_the_test_schema(monkeypatch):
    seen = []
    monkeypatch.setattr(integration, "run_sql", lambda w, s, **ctx: seen.append((s, ctx)))
    integration.create_health_view("w")
    assert seen[0][0].startswith("-- Gold: pipeline health")
    assert seen[0][1]["schema"] == "lakestream_test"


def test_every_assertion_and_fixture_exists():
    names = {p.name for p in integration.ASSERTIONS.glob("*.sql")}
    assert len(names) == 5
    assert pathlib.Path(integration.FIXTURES / "stores.csv").exists()
