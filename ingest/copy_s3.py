"""Copy new S3 files into the lakestream volume and log the run.

Runs as the first task of the daily ingest job (see databricks.yml). A file is
skipped when the volume already holds the same name with the same content. Same name with
different content is logged as changed and left alone: a correction arrives as a new file
name (decision: LorexGitHub/LakeStream#4). Every run appends one row to ingest_run_log,
and a failed run raises so the pipeline task after it does not start.

Content is compared by ETag. S3 gives a plain MD5 for single-part uploads, so the volume
file's MD5 is compared; a multipart ETag (it contains "-") cannot be recomputed, so those
fall back to size.
"""

import datetime
import hashlib
import importlib
import pathlib
import uuid

BUCKET = "lakestream"
PREFIX = "pulse/"
VOLUME = pathlib.Path("/Volumes/workspace/default/lakestream")
LOG_TABLE = "workspace.default.ingest_run_log"
SCOPE = "aws"
LOG_SCHEMA = (
    "run_id STRING, started_at TIMESTAMP, finished_at TIMESTAMP, status STRING, "
    "files_copied INT, files_skipped INT, files_changed INT, bytes_copied BIGINT, error STRING"
)


def md5_of(path):
    digest = hashlib.md5(usedforsecurity=False)
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def same_content(obj, local):
    etag = obj["ETag"].strip('"')
    if "-" in etag:
        return local.stat().st_size == obj["Size"]
    return md5_of(local) == etag


def list_objects(s3, bucket, prefix):
    for page in s3.get_paginator("list_objects_v2").paginate(Bucket=bucket, Prefix=prefix):
        for obj in page.get("Contents", []):
            if not obj["Key"].endswith("/"):
                yield obj


def classify(obj, volume):
    """Return 'copy', 'skip' or 'changed' for one S3 object against the volume."""
    local = volume / obj["Key"]
    if not local.exists():
        return "copy"
    return "skip" if same_content(obj, local) else "changed"


def download(s3, bucket, obj, volume):
    local = volume / obj["Key"]
    local.parent.mkdir(parents=True, exist_ok=True)
    partial = local.with_name(local.name + ".part")
    s3.download_file(bucket, obj["Key"], str(partial))
    partial.replace(local)


def copy_new(s3, bucket, prefix, volume, counts):
    for obj in list_objects(s3, bucket, prefix):
        action = classify(obj, volume)
        if action == "copy":
            download(s3, bucket, obj, volume)
            counts["copied"] += 1
            counts["bytes"] += obj["Size"]
        elif action == "skip":
            counts["skipped"] += 1
        else:
            print(f"changed in S3, not overwritten: {obj['Key']}")
            counts["changed"] += 1


def log_run(spark, row):
    spark.sql(f"CREATE TABLE IF NOT EXISTS {LOG_TABLE} ({LOG_SCHEMA})")
    spark.createDataFrame([row], schema=LOG_SCHEMA).write.mode("append").saveAsTable(LOG_TABLE)


def run(spark, s3, bucket=BUCKET, prefix=PREFIX, volume=VOLUME):
    run_id = str(uuid.uuid4())
    started = datetime.datetime.now(datetime.UTC)
    counts = {"copied": 0, "skipped": 0, "changed": 0, "bytes": 0}
    status, error = "success", None
    try:
        copy_new(s3, bucket, prefix, volume, counts)
    except Exception as exc:
        status, error = "failed", str(exc)[:1000]
        raise
    finally:
        finished = datetime.datetime.now(datetime.UTC)
        log_run(
            spark,
            (run_id, started, finished, status, *(counts[k] for k in ("copied", "skipped", "changed", "bytes")), error),
        )
    print(f"copied {counts['copied']}, skipped {counts['skipped']}, changed {counts['changed']}")
    return counts


def main():  # pragma: no cover - needs a Databricks runtime
    boto3 = importlib.import_module("boto3")
    spark = importlib.import_module("pyspark.sql").SparkSession.builder.getOrCreate()
    secrets = importlib.import_module("pyspark.dbutils").DBUtils(spark).secrets
    s3 = boto3.client(
        "s3",
        region_name="eu-north-1",
        aws_access_key_id=secrets.get(SCOPE, "key_id"),
        aws_secret_access_key=secrets.get(SCOPE, "secret"),
    )
    run(spark, s3)


if __name__ == "__main__":  # pragma: no cover
    main()
