import load_next_week as lnw
import pytest


@pytest.fixture
def workspace(tmp_path, monkeypatch):
    for name in ["w1.csv", "w2.csv", "w3.csv"]:
        (tmp_path / name).write_text("x")
    state = {"remote": {"w1.csv"}, "calls": [], "sql": []}

    def databricks(*args, **_):
        state["calls"].append(args)
        if args[:2] == ("fs", "ls"):
            return [{"name": n} for n in sorted(state["remote"])]
        return ""

    def run_sql(warehouse, statement):
        state["sql"].append(statement)
        return [[10, 2]]

    monkeypatch.setattr(lnw, "LOCAL", tmp_path)
    monkeypatch.setattr(lnw, "databricks", databricks)
    monkeypatch.setattr(lnw, "default_warehouse", lambda: "w")
    monkeypatch.setattr(lnw, "run_sql", run_sql)
    return state


def run(monkeypatch, *args):
    monkeypatch.setattr("sys.argv", ["load_next_week.py", *args])
    lnw.main()


def test_uploads_only_the_oldest_missing_week(workspace, monkeypatch, capsys):
    run(monkeypatch)
    uploads = [c for c in workspace["calls"] if c[:2] == ("fs", "cp")]
    assert len(uploads) == 1
    assert uploads[0][3].endswith("/w2.csv")
    assert workspace["sql"][: len(lnw.REFRESH)] == lnw.REFRESH
    assert "1 files left" in capsys.readouterr().out


def test_stops_when_every_week_is_loaded(workspace, monkeypatch, capsys):
    workspace["remote"] |= {"w2.csv", "w3.csv"}
    run(monkeypatch)
    assert workspace["sql"] == []
    assert "already loaded" in capsys.readouterr().out


def test_reset_empties_the_folder_and_fully_refreshes_streaming_tables(workspace, monkeypatch):
    run(monkeypatch, "--reset")
    assert [c[2] for c in workspace["calls"] if c[:2] == ("fs", "rm")] == [f"{lnw.VOLUME}/w1.csv"]
    assert workspace["sql"] == [s + " FULL" for s in lnw.REFRESH[:2]] + lnw.REFRESH[2:]


def test_run_sql_polls_and_fails_loudly(monkeypatch):
    responses = [
        {"statement_id": "s", "status": {"state": "RUNNING"}},
        {"status": {"state": "SUCCEEDED"}, "result": {"data_array": [[1]]}},
    ]
    monkeypatch.setattr(lnw, "databricks", lambda *a, body=None: responses.pop(0))
    assert lnw.run_sql("w", "SELECT 1") == [[1]]
    failed = {"statement_id": "s", "status": {"state": "FAILED"}}
    monkeypatch.setattr(lnw, "databricks", lambda *a, body=None: failed)
    with pytest.raises(SystemExit, match="SELECT 1"):
        lnw.run_sql("w", "SELECT 1")
