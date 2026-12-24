<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logo-full-dark-bg.png">
    <img src="assets/logo-full-light-bg.png" width="420" alt="Store Atlas">
  </picture>
</p>

# Store Atlas

A hands-on Databricks data engineering project using sample transaction and user data stored in Amazon S3.

The project started as LakeStream, so the S3 bucket, the volume path (`/Volumes/workspace/default/lakestream`) and some file names still use that name.

## Inspiration

This project is inspired by the [Data Engineering](https://github.com/AlexTheAnalyst/DatabricksSeries/tree/main/Data%20Engineering) section of Alex The Analyst's DatabricksSeries. The sample datasets come from there; all credit for them goes to the original author.

## Contents

- `transactions/`: weekly transaction files
- `users_dirty.csv`: user data for cleaning exercises

## Store Atlas Pulse

A live world map where every purchase pulses on its store, with World and per-continent views. It runs on synthetic data (seeded, 9,700 transactions across 41 stores), kept apart from the video datasets above.

1. `python synthetic/generate.py` writes weekly CSVs and `stores.csv` to `synthetic/`.
2. Upload them to `/Volumes/workspace/default/lakestream/pulse/`, then deploy and run the pipeline from the Databricks Asset Bundle: `databricks bundle deploy -t dev` and `databricks bundle run lakestream_pulse -t dev`. It runs `pipelines/lakestream_pulse.sql`: Auto Loader bronze, silver with data quality expectations, and the `gold_pulse_events` map feed. The `test` target writes to schema `workspace.lakestream_test` instead of `workspace.default`.
   To load new weekly files from S3 instead, put them under `s3://lakestream/pulse/` (same layout as the volume's `pulse/` folder) and run the daily job: `databricks bundle run daily_ingest -t dev`. It runs `ingest/copy_s3.py` (copies files the volume lacks, skips identical ones, logs each run to `workspace.default.ingest_run_log`), then updates the pipeline, then recreates the `gold_pipeline_health` view in the bundle's catalog and schema (`pipelines/gold_pipeline_health.sql`: one row per metric; only the pipeline owner can query it, because it reads the event log). It is scheduled for 06:00 UTC.
   **Integration test:** `python integration/run.py` deploys the `test` target, uploads the small hand-counted fixtures in `integration/fixtures/pulse/` to the volume `workspace.lakestream_test.fixtures`, full-refreshes the pipeline, creates the health view, and runs every query in `integration/assertions/` (row counts per layer, silver dedup, no unknown stores in the fact, fact revenue = silver revenue, health view populated). Each query returns one row per violation; any row fails the run. It never touches S3 or `workspace.default`; the test copy of `daily_ingest` is paused.
   The same deploy creates the Store Atlas dashboard (`dashboards/store_atlas.lvdash.json`) on the SQL warehouse named by the `warehouse_id` variable (default lookup: `Serverless Starter Warehouse`; override with `--var warehouse_id=<id>`). Sales charts read `gold_pulse_sales_fact`, so the date, store and category filters apply to all of them; the pipeline-health panel reads `gold_pipeline_health`. Week-over-week groups by calendar `week_start`, and timestamps are treated as store-local time. The dashboard embeds the owner's credentials because only the pipeline owner can query the health view.
3. `python pulse/build.py` reads `gold_pulse_events` with your Databricks CLI login and writes `pulse/index.html`. Open it in a browser.
