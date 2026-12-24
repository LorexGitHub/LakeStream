"""Job task: (re)create the gold_pipeline_health view after the pipeline update.

The view reads the pipeline event log, so it cannot live inside the pipeline (decision: LorexGitHub/LakeStream#10).
"""

import importlib
import pathlib
import sys


def run(spark, catalog, schema, sql_file):
    # The view's unqualified names must resolve where the pipeline writes (the bundle's catalog and schema).
    spark.sql(f"USE CATALOG `{catalog}`")
    spark.sql(f"USE SCHEMA `{schema}`")
    spark.sql(pathlib.Path(sql_file).read_text(encoding="utf-8"))
    print("created gold_pipeline_health")


def main():  # pragma: no cover - needs a Databricks runtime
    # The bundle passes the SQL path, because Databricks script tasks may not define __file__.
    catalog, schema, sql_file = sys.argv[1:4]
    run(importlib.import_module("pyspark.sql").SparkSession.builder.getOrCreate(), catalog, schema, sql_file)


if __name__ == "__main__":  # pragma: no cover
    main()
