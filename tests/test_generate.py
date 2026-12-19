import csv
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
    for path in generated.glob("*.csv"):
        with path.open() as f:
            for r in csv.DictReader(f):
                ids.append(r["transaction_id"])
                assert int(r["quantity"]) > 0
                assert abs(float(r["total_amount"]) - int(r["quantity"]) * float(r["unit_price"])) < 0.01
                assert r["store_location"] in stores
    assert len(ids) == len(set(ids))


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
