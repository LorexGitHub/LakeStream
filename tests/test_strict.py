import json

import pytest
import strict


def test_counts_groups_by_file_and_rule():
    assert strict.counts([("a.py", "S311"), ("a.py", "S311"), ("b.sql", "LT02")]) == {
        "a.py|S311": 2,
        "b.sql|LT02": 1,
    }


@pytest.mark.parametrize(
    ("baseline", "current", "grown", "shrunk"),
    [
        ({"a|X": 2}, {"a|X": 2}, {}, {}),
        ({"a|X": 2}, {"a|X": 3}, {"a|X": (2, 3)}, {}),
        ({}, {"b|Y": 1}, {"b|Y": (0, 1)}, {}),
        ({"a|X": 2}, {"a|X": 1}, {}, {"a|X": (2, 1)}),
        ({"a|X": 2}, {}, {}, {"a|X": (2, 0)}),
    ],
)
def test_compare(baseline, current, grown, shrunk):
    assert strict.compare(baseline, current) == (grown, shrunk)


@pytest.fixture
def repo(tmp_path, monkeypatch):
    baseline = tmp_path / "strict-baseline.json"
    monkeypatch.setattr(strict, "BASELINE", baseline)
    monkeypatch.setattr(strict, "ruff_violations", lambda: [("a.py", "S311")])
    monkeypatch.setattr(strict, "sql_violations", lambda: [("p.sql", "LT02")])
    monkeypatch.setattr(strict, "base_baseline", lambda ref: {"a.py|S311": 1, "p.sql|LT02": 1})
    return baseline


def run(monkeypatch, *args):
    monkeypatch.setattr("sys.argv", ["strict.py", *args])
    return strict.main()


def test_update_then_check_passes(repo, monkeypatch):
    assert run(monkeypatch, "--update") == 0
    assert json.loads(repo.read_text()) == {"a.py|S311": 1, "p.sql|LT02": 1}
    assert run(monkeypatch, "--base-ref", "origin/main") == 0


def test_check_fails_on_growth_shrinkage_and_a_raised_baseline(repo, monkeypatch, capsys):
    repo.write_text(json.dumps({"a.py|S311": 1}))
    assert run(monkeypatch) == 1
    repo.write_text(json.dumps({"a.py|S311": 1, "p.sql|LT02": 2}))
    assert run(monkeypatch) == 1
    repo.write_text(json.dumps({"a.py|S311": 1, "p.sql|LT02": 1, "z.py|N801": 0}))
    monkeypatch.setattr(strict, "base_baseline", lambda ref: {})
    assert run(monkeypatch, "--base-ref", "origin/main") == 1
    assert "raised against origin/main" in capsys.readouterr().out


def test_a_ref_without_a_baseline_bootstraps(repo, monkeypatch):
    run(monkeypatch, "--update")
    monkeypatch.setattr(strict, "base_baseline", lambda ref: None)
    assert run(monkeypatch, "--base-ref", "origin/main") == 0
