import subprocess

import pytest
import warehouse


@pytest.mark.parametrize(("stdout", "parsed"), [('{"a": 1}', {"a": 1}), ("[1]", [1]), ("copied\n", "copied")])
def test_databricks_parses_json_and_keeps_plain_text(monkeypatch, stdout, parsed):
    calls = []

    def run(cmd, **_):
        calls.append(cmd)
        return subprocess.CompletedProcess(cmd, 0, stdout=stdout)

    monkeypatch.setattr(warehouse.subprocess, "run", run)
    assert warehouse.databricks("api", "post", "/x", body={"k": 1}) == parsed
    assert calls[0][-2:] == ["--json", '{"k": 1}']


def test_default_warehouse_prefers_a_running_one(monkeypatch):
    warehouses = [{"id": "a", "state": "STOPPED"}, {"id": "b", "state": "RUNNING"}]
    monkeypatch.setattr(warehouse, "databricks", lambda *a: warehouses)
    assert warehouse.default_warehouse() == "b"
    monkeypatch.setattr(warehouse, "databricks", lambda *a: warehouses[:1])
    assert warehouse.default_warehouse() == "a"


def fake_api(responses):
    def databricks(*args, body=None):
        return responses.pop(0)

    return databricks


def test_fetch_rows_polls_then_follows_chunks(monkeypatch):
    responses = [
        {"statement_id": "s", "status": {"state": "PENDING"}},
        {"status": {"state": "SUCCEEDED"}, "result": {"data_array": [[1]], "next_chunk_internal_link": "/chunk/1"}},
        {"data_array": [[2]]},
    ]
    monkeypatch.setattr(warehouse, "databricks", fake_api(responses))
    assert warehouse.fetch_rows("w", "SELECT 1") == [[1], [2]]


def test_fetch_rows_fails_on_a_failed_statement(monkeypatch):
    monkeypatch.setattr(warehouse, "databricks", fake_api([{"statement_id": "s", "status": {"state": "FAILED"}}]))
    with pytest.raises(SystemExit, match="query failed"):
        warehouse.fetch_rows("w", "SELECT 1")
