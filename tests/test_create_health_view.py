import pathlib
import re

import create_health_view

ROOT = pathlib.Path(__file__).resolve().parent.parent
SQL_FILE = ROOT / "pipelines" / "gold_pipeline_health.sql"

METRICS = [
    "last_ingest",
    "freshness_hours",
    "files_loaded",
    "rows_bronze",
    "rows_silver",
    "rows_gold",
    "rescued_rows",
    "dropped_rows.",
    "warned_rows.",
    "last_run_status",
]


class FakeSpark:
    def __init__(self):
        self.statements = []

    def sql(self, statement):
        self.statements.append(statement)


def test_run_selects_the_pipeline_schema_before_creating_the_view():
    spark = FakeSpark()
    create_health_view.run(spark, "workspace", "lakestream_test", str(SQL_FILE))
    assert spark.statements[:2] == ["USE CATALOG `workspace`", "USE SCHEMA `lakestream_test`"]
    assert len(spark.statements) == 3
    assert "CREATE OR REPLACE VIEW gold_pipeline_health" in spark.statements[2]


def test_view_defines_every_metric():
    sql = SQL_FILE.read_text()
    for metric in METRICS:
        assert f"'{metric}" in sql


def test_bundle_passes_an_sql_path_that_exists():
    path = re.search(r"\$\{workspace\.file_path\}/(\S+\.sql)", (ROOT / "databricks.yml").read_text())
    assert (ROOT / path.group(1)) == SQL_FILE


def test_view_strips_the_catalog_and_schema_from_event_log_datasets():
    # The event log reports workspace.default.pulse_transactions_validated; the view compares bare names.
    assert "substring_index(e.dataset, '.', -1) AS dataset" in SQL_FILE.read_text()
