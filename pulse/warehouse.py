"""Run Databricks CLI commands and SQL queries with your CLI login (`databricks auth login`)."""

import json
import shutil
import subprocess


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


def fetch_rows(warehouse, statement):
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
