import pathlib
import subprocess
import sys

import pytest
import run as integration


@pytest.fixture
def calls(monkeypatch):
    log = []
    monkeypatch.setattr(integration, "databricks", lambda *args, **_: log.append(args))
    return log


def test_script_imports_without_pytest_path_setup(tmp_path):
    script = pathlib.Path(integration.__file__)
    code = f"import runpy; runpy.run_path({str(script)!r}, run_name='imported')"
    subprocess.run([sys.executable, "-c", code], check=True, cwd=tmp_path)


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
    assert len(names) == 6
    assert pathlib.Path(integration.FIXTURES / "stores.csv").exists()


@pytest.mark.parametrize(("broken", "exit_code"), [({}, 0), ({"01_row_counts.sql": [["silver", "6", "7"]]}, 1)])
def test_main_exits_nonzero_only_when_an_assertion_breaks(monkeypatch, capsys, broken, exit_code):
    steps = []
    monkeypatch.setattr(integration, "deploy_and_run_pipeline", lambda: steps.append("pipeline"))
    monkeypatch.setattr(integration, "default_warehouse", lambda: "w")
    monkeypatch.setattr(integration, "create_health_view", lambda w: steps.append("view"))
    monkeypatch.setattr(integration, "failures", lambda w, files: steps.append("assertions") or broken)
    with pytest.raises(SystemExit) as stop:
        integration.main()
    assert stop.value.code == exit_code
    assert steps == ["pipeline", "view", "assertions"]
    out = capsys.readouterr().out
    assert f"{6 - len(broken)} of 6 assertions passed" in out
    assert all(f"FAILED {name}" in out for name in broken)
