import json

import export
import pytest

W1, W2 = "2025-01-06", "2025-01-13"


def kept(week, tid, store="Paris"):
    return [week, tid, f"{week} 09:00:00", "Mug", "1", "10.00", store, "true", None]


def layer_rows(week, **counts):
    return [[week, layer, str(n), str(total)] for layer, (n, total) in counts.items()]


def tables():
    """What Databricks returns: week 1 has one sale and a duplicate, week 2 one sale and an unknown store."""
    return {
        export.STORES: [["Paris", "2.35", "48.86", "Europe"]],
        export.ROWS: [
            kept(W1, "T1"),
            [W1, "T1", f"{W1} 09:00:00", "Mug", "1", "10.00", "Paris", "true", "duplicate"],
            kept(W2, "T2"),
            [W2, "T3", f"{W2} 09:00:00", "Mug", "1", "10.00", "Atlantis", "false", "known_store"],
        ],
        export.LAYERS: [
            *layer_rows(W1, bronze=(2, 2), silver=(1, 1), rejects=(1, 1), events=(1, 1), fact_orders=(1, 1)),
            *layer_rows(W2, bronze=(2, 4), silver=(1, 2), rejects=(1, 2), events=(1, 2), fact_orders=(1, 2)),
        ],
        export.SALES: [
            [week, dim, store, name, str(n), str(n), str(10.0 * n), "10.0"]
            for week, n in ((W1, 1), (W2, 2))
            for dim, store, name in (
                ("total", None, None),
                ("region", None, "Europe"),
                ("category", None, "Kitchen"),
                ("store", "Paris", None),
                ("store_category", "Paris", "Kitchen"),
                ("store_product", "Paris", "Mug"),
            )
        ],
        export.REJECTS: [
            [W1, None, None, "1"],
            [W1, None, "duplicate", "1"],
            [W1, "Paris", None, "1"],
            [W1, "Paris", "duplicate", "1"],
            [W2, None, None, "2"],
            [W2, None, "duplicate", "1"],
            [W2, None, "known_store", "1"],
            [W2, "Paris", None, "1"],
            [W2, "Paris", "duplicate", "1"],
        ],
    }


@pytest.fixture
def run_export(tmp_path, monkeypatch):
    def run(data):
        monkeypatch.setattr(export, "DATA", tmp_path / "data")
        monkeypatch.setattr(export, "fetch_rows", lambda warehouse, query: data[query])
        monkeypatch.setattr("sys.argv", ["export.py", "--warehouse", "w"])
        export.main()
        return {p.name: json.loads(p.read_text(encoding="utf-8")) for p in (tmp_path / "data").iterdir()}

    return run


def test_exports_one_snapshot_per_week(run_export, tmp_path):
    (tmp_path / "data").mkdir()
    (tmp_path / "data" / "batch-1999-01-04.json").write_text("{}")
    files = run_export(tables())
    assert files["index.json"] == {
        "stores": [{"name": "Paris", "lon": 2.35, "lat": 48.86, "region": "Europe"}],
        "batches": [f"batch-{W1}.json", f"batch-{W2}.json"],
        "top_revenue": 20.0,
        "tables": {"bronze": 4, "silver": 2, "rejects": 2, "events": 2, "fact_orders": 2},
    }
    assert set(files) == {"index.json", f"batch-{W1}.json", f"batch-{W2}.json"}
    assert files[f"batch-{W2}.json"] == {
        "week": W2,
        "rows": [
            ["T2", f"{W2} 09:00:00", "Mug", "1", "10.00", "Paris", True, None],
            ["T3", f"{W2} 09:00:00", "Mug", "1", "10.00", "Atlantis", False, "known_store"],
        ],
        "layers": {"bronze": [2, 4], "silver": [1, 2], "rejects": [1, 2], "events": [1, 2], "fact_orders": [1, 2]},
        "orders": 2,
        "revenue": 20.0,
        "regions": [["Europe", 20.0]],
        "categories": [["Kitchen", 20.0]],
        "top_stores": [["Paris", 20.0]],
        "reasons": [["duplicate", 1], ["known_store", 1]],
        "stores": {
            "Paris": {
                "orders": 2,
                "revenue": 20.0,
                "basket": 10.0,
                "best": ["Mug", 2],
                "categories": [["Kitchen", 20.0]],
                "rejected": 1,
                "reasons": [["duplicate", 1]],
            }
        },
    }


def test_writes_nothing_when_the_tables_disagree(run_export, tmp_path):
    data = tables()
    data[export.ROWS].pop()
    with pytest.raises(SystemExit, match=f"{W2}: bronze = exported rows: 4 != 3"):
        run_export(data)
    assert not (tmp_path / "data").exists()


def test_rejects_a_source_file_without_a_week(run_export):
    data = tables()
    data[export.ROWS].append(kept(None, "T9"))
    with pytest.raises(SystemExit, match="weeks of the source files"):
        run_export(data)


def test_export_never_reads_customer_ids():
    assert not any("customer" in query for query in tables())
