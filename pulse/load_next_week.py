"""Upload the next synthetic week to the volume and refresh the Pulse tables.

Shows incremental ingestion: each run adds one weekly file, and the bronze
streaming table reads only that new file. Export the globe data afterwards with
python showcase/export.py.

Run:  python pulse/load_next_week.py           # load one more week
      python pulse/load_next_week.py --reset   # empty the volume folder and tables, start over
"""

import argparse
import pathlib

from warehouse import databricks, default_warehouse

ROOT = pathlib.Path(__file__).parent.parent
LOCAL = ROOT / "synthetic" / "transactions"
VOLUME = "dbfs:/Volumes/workspace/default/lakestream/pulse/transactions"
REFRESH = [
    "REFRESH STREAMING TABLE workspace.default.pulse_transactions_bronze",
    "REFRESH STREAMING TABLE workspace.default.pulse_transactions_validated",
    "REFRESH MATERIALIZED VIEW workspace.default.pulse_transactions_silver",
    "REFRESH MATERIALIZED VIEW workspace.default.gold_pulse_events",
    "REFRESH MATERIALIZED VIEW workspace.default.gold_pulse_sales_fact",
    "REFRESH MATERIALIZED VIEW workspace.default.gold_pulse_customers",
    "REFRESH MATERIALIZED VIEW workspace.default.gold_pulse_rejects",
]


def run_sql(warehouse, statement, **context):
    res = databricks(
        "api",
        "post",
        "/api/2.0/sql/statements",
        body={"warehouse_id": warehouse, "statement": statement, "wait_timeout": "50s", **context},
    )
    while res["status"]["state"] in ("PENDING", "RUNNING"):
        res = databricks("api", "get", f"/api/2.0/sql/statements/{res['statement_id']}")
    if res["status"]["state"] != "SUCCEEDED":
        raise SystemExit(f"{statement}\nfailed: {res['status']}")
    return res.get("result", {}).get("data_array", [])


def remote_files():
    return {f["name"] for f in databricks("fs", "ls", VOLUME, "-o", "json")}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reset", action="store_true")
    reset = ap.parse_args().reset
    warehouse = default_warehouse()

    if reset:
        for name in remote_files():
            databricks("fs", "rm", f"{VOLUME}/{name}")
        for statement in REFRESH[:2]:
            run_sql(warehouse, statement + " FULL")
        for statement in REFRESH[2:]:
            run_sql(warehouse, statement)
        print("reset: volume folder and Pulse tables are empty")
        return

    loaded = remote_files()
    missing = sorted(p for p in LOCAL.glob("*.csv") if p.name not in loaded)
    if not missing:
        print("all files are already loaded (use --reset to start over)")
        return
    nxt = missing[0]
    databricks("fs", "cp", str(nxt), f"{VOLUME}/{nxt.name}")
    for statement in REFRESH:
        run_sql(warehouse, statement)
    rows, files = run_sql(
        warehouse, "SELECT count(*), count(DISTINCT source_file) FROM workspace.default.pulse_transactions_bronze"
    )[0]
    print(f"loaded {nxt.name}: bronze now has {rows} rows from {files} files, {len(missing) - 1} files left")


if __name__ == "__main__":
    main()
