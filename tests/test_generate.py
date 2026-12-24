import csv
import datetime as dt
import pathlib

import generate
import pytest

ROOT = pathlib.Path(__file__).parent.parent


def rows(path):
    with path.open(newline="") as f:
        return list(csv.reader(f))


@pytest.fixture
def generated(tmp_path, monkeypatch):
    out = tmp_path / "transactions"
    monkeypatch.setattr(generate, "OUT", out)
    generate.main()
    return out


def test_reruns_reproduce_the_committed_files(generated):
    committed = ROOT / "synthetic" / "transactions"
    names = sorted(p.name for p in committed.glob("*.csv"))
    assert sorted(p.name for p in generated.glob("*.csv")) == names
    for name in names:
        assert rows(generated / name) == rows(committed / name), name
    assert rows(generated.parent / "stores.csv") == rows(ROOT / "synthetic" / "stores.csv")


def test_rows_obey_the_silver_rules(generated):
    with (generated.parent / "stores.csv").open() as f:
        stores = {r["store_location"] for r in csv.DictReader(f)}
    ids = []
    for path in generated.glob("*[0-9].csv"):
        with path.open() as f:
            for r in csv.DictReader(f):
                ids.append(r["transaction_id"])
                assert int(r["quantity"]) > 0
                assert abs(float(r["total_amount"]) - int(r["quantity"]) * float(r["unit_price"])) < 0.01
                assert r["store_location"] in stores
    assert len(ids) == len(set(ids))


def broken_rules(row, stores):
    """The silver rules a raw row breaks, checked the way pipelines/lakestream_pulse.sql does."""
    try:
        dt.datetime.strptime(row["transaction_date"], "%Y-%m-%d %H:%M:%S")
        valid_time = True
    except ValueError:
        valid_time = False
    quantity = int(row["quantity"])
    checks = {
        "valid_id": row["transaction_id"] != "",
        "valid_time": valid_time,
        "positive_qty": quantity > 0,
        "amount_math": abs(float(row["total_amount"]) - quantity * float(row["unit_price"])) < 0.01,
        "known_store": row["store_location"] in stores,
    }
    return {rule for rule, passed in checks.items() if not passed}


def test_dirty_files_hold_only_broken_rows_and_exact_copies(generated):
    with (generated.parent / "stores.csv").open() as f:
        stores = {r["store_location"] for r in csv.DictReader(f)}
    dirty_files = sorted(generated.glob("*_dirty.csv"))
    assert len(dirty_files) == generate.WEEKS
    for path in dirty_files:
        clean = rows(path.with_name(path.name.replace("_dirty", "")))
        with path.open(newline="") as f:
            dirty = list(csv.DictReader(f))
        broken = [r for r in dirty if broken_rules(r, stores)]
        copies = [r for r in dirty if not broken_rules(r, stores)]
        assert (len(broken), len(copies)) == (60, 25)
        assert all(list(r.values()) in clean for r in copies)
        assert set().union(*(broken_rules(r, stores) for r in broken)) == {
            "valid_id",
            "valid_time",
            "positive_qty",
            "amount_math",
            "known_store",
        }


@pytest.mark.parametrize(
    ("city", "region"),
    [
        ("New York", "North America"),
        ("Sao Paulo", "South America"),
        ("Sydney", "Oceania"),
        ("London", "Europe"),
        ("Lagos", "Africa"),
        ("Dubai", "Asia"),
        ("Tokyo", "Asia"),
    ],
)
def test_region_of(city, region):
    lon, lat, _ = generate.CITIES[city]
    assert generate.region_of(lon, lat) == region
