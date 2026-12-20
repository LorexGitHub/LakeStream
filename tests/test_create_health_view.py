import create_health_view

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
    create_health_view.run(spark, "workspace", "lakestream_test")
    assert spark.statements[:2] == ["USE CATALOG `workspace`", "USE SCHEMA `lakestream_test`"]
    assert len(spark.statements) == 3
    assert "CREATE OR REPLACE VIEW gold_pipeline_health" in spark.statements[2]


def test_view_defines_every_metric():
    sql = create_health_view.SQL_FILE.read_text()
    for metric in METRICS:
        assert f"'{metric}" in sql
