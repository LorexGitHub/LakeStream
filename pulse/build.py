"""Build Store Atlas Pulse (pulse/index.html) from the gold_pulse_events table.

Uses your Databricks CLI login (`databricks auth login`) and a SQL warehouse.
Run: python pulse/build.py [--warehouse <id>]
"""

import argparse
import json
import pathlib
import shutil
import subprocess
import urllib.request

HERE = pathlib.Path(__file__).parent
TABLE = "workspace.default.gold_pulse_events"
WORLD_URL = "https://cdn.jsdelivr.net/npm/world-atlas@2.0.2/countries-50m.json"
QUERY = f"""
SELECT date_format(transaction_ts, 'yyyy-MM-dd HH:mm:ss'), store_location, region,
       longitude, latitude, category, product_name, CAST(total_amount AS DOUBLE)
FROM {TABLE} ORDER BY transaction_ts
"""


def databricks(*args, body=None):
    cli = shutil.which("databricks") or "databricks"
    cmd = [cli, *args] + (["--json", json.dumps(body)] if body else [])
    # stderr stays on the terminal, so a failed command shows its reason.
    out = subprocess.run(cmd, check=True, stdout=subprocess.PIPE, text=True).stdout.strip()
    return json.loads(out) if out[:1] in ("[", "{") else out  # fs cp/rm print plain text


def default_warehouse():
    warehouses = databricks("warehouses", "list", "-o", "json")
    running = [w for w in warehouses if w["state"] == "RUNNING"]
    return (running or warehouses)[0]["id"]


def fetch_rows(warehouse, statement=QUERY):
    res = databricks(
        "api",
        "post",
        "/api/2.0/sql/statements",
        body={
            "warehouse_id": warehouse,
            "statement": statement,
            "wait_timeout": "50s",
            "disposition": "INLINE",
            "format": "JSON_ARRAY",
        },
    )
    while res["status"]["state"] in ("PENDING", "RUNNING"):
        res = databricks("api", "get", f"/api/2.0/sql/statements/{res['statement_id']}")
    if res["status"]["state"] != "SUCCEEDED":
        raise SystemExit(f"query failed: {res['status']}")
    rows = list(res["result"].get("data_array", []))
    chunk = res["result"].get("next_chunk_internal_link")
    while chunk:
        part = databricks("api", "get", chunk)
        rows += part.get("data_array", [])
        chunk = part.get("next_chunk_internal_link")
    return rows


def world_atlas():
    cache = HERE / ".world-atlas-countries-50m.json"
    if not cache.exists():
        cache.write_bytes(urllib.request.urlopen(WORLD_URL).read())
    return cache.read_text(encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--warehouse", help="SQL warehouse id (default: first running warehouse)")
    rows = fetch_rows(ap.parse_args().warehouse or default_warehouse())
    payload = to_payload(rows)
    html = (HERE / "template.html").read_text(encoding="utf-8")
    html = html.replace("__WORLD__", world_atlas()).replace("__DATA__", json.dumps(payload, separators=(",", ":")))
    (HERE / "index.html").write_text(html, encoding="utf-8")
    print(f"{len(payload['tx'])} transactions from {TABLE}, {len(payload['cities'])} stores -> {HERE / 'index.html'}")


def to_payload(rows):
    """Shape gold_pulse_events rows into the compact JSON the map reads: stores and categories become indexes."""
    cities = {}
    for _, store, region, lon, lat, *_ in rows:
        cities.setdefault(store, [float(lon), float(lat), region])
    names, cats = list(cities), sorted({r[5] for r in rows})
    tx = [
        [ts, names.index(store), cats.index(cat), float(amount), product]
        for ts, store, _, _, _, cat, product, amount in rows
    ]
    return {"cities": cities, "cats": cats, "tx": tx}


if __name__ == "__main__":
    main()
