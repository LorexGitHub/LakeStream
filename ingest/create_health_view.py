"""Job task: (re)create the gold_pipeline_health view after the pipeline update.

The view reads the pipeline event log, so it cannot live inside the pipeline (decision: LorexGitHub/LakeStream#10).
"""

import importlib
import pathlib
import sys

SQL_FILE = pathlib.Path(__file__).resolve().parent.parent / "pipelines" / "gold_pipeline_health.sql"


def run(spark, catalog, schema, sql_file=SQL_FILE):
    # The view's unqualified names must resolve where the pipeline writes (the bundle's catalog and schema).
    spark.sql(f"USE CATALOG `{catalog}`")
    spark.sql(f"USE SCHEMA `{schema}`")
    spark.sql(sql_file.read_text())
    print("created gold_pipeline_health")


def main():  # pragma: no cover - needs a Databricks runtime
    catalog, schema = sys.argv[1:3]
    run(importlib.import_module("pyspark.sql").SparkSession.builder.getOrCreate(), catalog, schema)


if __name__ == "__main__":  # pragma: no cover
    main()
