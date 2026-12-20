"""Job task: (re)create the gold_pipeline_health view after the pipeline update.

The view reads the pipeline event log, so it cannot live inside the pipeline (decision: LorexGitHub/LakeStream#10).
"""

import importlib
import pathlib

SQL_FILE = pathlib.Path(__file__).resolve().parent.parent / "pipelines" / "gold_pipeline_health.sql"


def run(spark, sql_file=SQL_FILE):
    spark.sql(sql_file.read_text())
    print("created gold_pipeline_health")


def main():  # pragma: no cover - needs a Databricks runtime
    run(importlib.import_module("pyspark.sql").SparkSession.builder.getOrCreate())


if __name__ == "__main__":  # pragma: no cover
    main()
