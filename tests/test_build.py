import json
import subprocess

import build
import pytest

ROW = ["2025-01-06 08:00:00", "London", "Europe", "-0.13", "51.51", "Kitchen", "Mug", "14.99"]


def test_to_payload_indexes_stores_and_categories():
    rows = [
        ROW,
        ["2025-01-06 09:00:00", "Tokyo", "Asia", "139.69", "35.69", "Apparel", "Shirt", "18.0"],
        ["2025-01-06 10:00:00", "London", "Europe", "-0.13", "51.51", "Apparel", "Shirt", "36.0"],
    ]
    assert build.to_payload(rows) == {
        "cities": {"London": [-0.13, 51.51, "Europe"], "Tokyo": [139.69, 35.69, "Asia"]},
        "cats": ["Apparel", "Kitchen"],
        "tx": [
            ["2025-01-06 08:00:00", 0, 1, 14.99, "Mug"],
            ["2025-01-06 09:00:00", 1, 0, 18.0, "Shirt"],
            ["2025-01-06 10:00:00", 0, 0, 36.0, "Shirt"],
        ],
    }


@pytest.mark.parametrize(("stdout", "parsed"), [('{"a": 1}', {"a": 1}), ("[1]", [1]), ("copied\n", "copied")])
def test_databricks_parses_json_and_keeps_plain_text(monkeypatch, stdout, parsed):
    calls = []

    def run(cmd, **_):
        calls.append(cmd)
        return subprocess.CompletedProcess(cmd, 0, stdout=stdout)

    monkeypatch.setattr(build.subprocess, "run", run)
    assert build.databricks("api", "post", "/x", body={"k": 1}) == parsed
    assert calls[0][-2:] == ["--json", '{"k": 1}']


def test_default_warehouse_prefers_a_running_one(monkeypatch):
    warehouses = [{"id": "a", "state": "STOPPED"}, {"id": "b", "state": "RUNNING"}]
    monkeypatch.setattr(build, "databricks", lambda *a: warehouses)
    assert build.default_warehouse() == "b"
    monkeypatch.setattr(build, "databricks", lambda *a: warehouses[:1])
    assert build.default_warehouse() == "a"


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
    monkeypatch.setattr(build, "databricks", fake_api(responses))
    assert build.fetch_rows("w") == [[1], [2]]


def test_fetch_rows_fails_on_a_failed_statement(monkeypatch):
    monkeypatch.setattr(build, "databricks", fake_api([{"statement_id": "s", "status": {"state": "FAILED"}}]))
    with pytest.raises(SystemExit, match="query failed"):
        build.fetch_rows("w")


def test_world_atlas_downloads_once(tmp_path, monkeypatch):
    monkeypatch.setattr(build, "HERE", tmp_path)
    downloads = []

    class Response:
        def read(self):
            downloads.append(1)
            return b"{}"

    monkeypatch.setattr(build.urllib.request, "urlopen", lambda url: Response())
    assert build.world_atlas() == build.world_atlas() == "{}"
    assert len(downloads) == 1


def test_main_writes_the_map(tmp_path, monkeypatch, capsys):
    (tmp_path / "template.html").write_text("W=__WORLD__;D=__DATA__", encoding="utf-8")
    monkeypatch.setattr(build, "HERE", tmp_path)
    monkeypatch.setattr(build, "fetch_rows", lambda warehouse: [ROW] if warehouse == "w1" else [])
    monkeypatch.setattr(build, "world_atlas", lambda: "{}")
    monkeypatch.setattr("sys.argv", ["build.py", "--warehouse", "w1"])
    build.main()
    html = (tmp_path / "index.html").read_text(encoding="utf-8")
    assert json.loads(html.split("D=")[1]) == build.to_payload([ROW])
    assert "1 transactions" in capsys.readouterr().out
