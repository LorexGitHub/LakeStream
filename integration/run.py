"""Deploy the bundle's test target, run the pipeline on the fixtures, and run the assertion SQL.

One command: python integration/run.py
Needs the Databricks CLI login (profile `lakestream`) and a SQL warehouse. Everything it writes lives in
schema workspace.lakestream_test. Each file in integration/assertions/ is one query that returns one row
per violation; any row fails the run (decision: LorexGitHub/LakeStream#12).
"""

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "pulse"))

from load_next_week import run_sql
from warehouse import databricks, default_warehouse

HERE = pathlib.Path(__file__).resolve().parent
FIXTURES = HERE / "fixtures" / "pulse"
ASSERTIONS = HERE / "assertions"
HEALTH_VIEW = HERE.parent / "pipelines" / "gold_pipeline_health.sql"
TARGET = "test"
CATALOG = "workspace"
SCHEMA = "lakestream_test"
VOLUME = f"dbfs:/Volumes/{CATALOG}/{SCHEMA}/fixtures/pulse"


def upload_fixtures():
    """Copy fixtures one file at a time, in name order, so a later file has a newer modification time."""
    for folder in ("transactions", "users"):
        databricks("fs", "mkdirs", f"{VOLUME}/{folder}")
    for path in sorted(p for p in FIXTURES.rglob("*") if p.is_file()):
        databricks("fs", "cp", str(path), f"{VOLUME}/{path.relative_to(FIXTURES).as_posix()}", "--overwrite")


def deploy_and_run_pipeline():
    databricks("bundle", "deploy", "-t", TARGET)
    upload_fixtures()
    # A full refresh makes every run start from empty tables, so the expected counts stay exact.
    databricks("bundle", "run", "lakestream_pulse", "-t", TARGET, "--full-refresh-all")


def create_health_view(warehouse):
    run_sql(warehouse, HEALTH_VIEW.read_text(), catalog=CATALOG, schema=SCHEMA)


def failures(warehouse, files=None):
    """Map each assertion file name to its violating rows; passing files are left out."""
    broken = {}
    for sql_file in files or sorted(ASSERTIONS.glob("*.sql")):
        rows = run_sql(warehouse, sql_file.read_text(), catalog=CATALOG, schema=SCHEMA)
        if rows:
            broken[sql_file.name] = rows
    return broken


def main():
    deploy_and_run_pipeline()
    warehouse = default_warehouse()
    create_health_view(warehouse)
    files = sorted(ASSERTIONS.glob("*.sql"))
    broken = failures(warehouse, files)
    for name, rows in broken.items():
        print(f"FAILED {name}: {rows}")
    print(f"{len(files) - len(broken)} of {len(files)} assertions passed")
    sys.exit(1 if broken else 0)


if __name__ == "__main__":  # pragma: no cover
    main()
