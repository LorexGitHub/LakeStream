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
    "last_run_status",
]


class FakeSpark:
    def __init__(self):
        self.statements = []

    def sql(self, statement):
        self.statements.append(statement)


def test_run_executes_the_view_definition():
    spark = FakeSpark()
    create_health_view.run(spark)
    assert len(spark.statements) == 1
    assert spark.statements[0].lstrip().startswith("-- Gold: pipeline health")
    assert "CREATE OR REPLACE VIEW gold_pipeline_health" in spark.statements[0]


def test_view_defines_all_seven_metrics():
    sql = create_health_view.SQL_FILE.read_text()
    for metric in METRICS:
        assert f"'{metric}" in sql
