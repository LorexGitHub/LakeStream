<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logo-full-dark-bg.png">
    <img src="assets/logo-full-light-bg.png" width="440" alt="Store Atlas">
  </picture>
</p>

# Store Atlas

A Databricks pipeline that cleans weekly store sales through bronze, silver and gold tables, and a public globe that replays the result one row at a time.

<p align="center">
  <a href="https://lorexgithub.github.io/StoreAtlas/demo.mp4"><img src="assets/demo.webp" width="880" alt="The globe turns to Europe, then plays the weeks at 10×. White rows fly to their stores and red rows fall away."></a>
</p>

<p align="center">
  <a href="https://lorexgithub.github.io/StoreAtlas/"><b>Open the globe</b></a> · <a href="https://lorexgithub.github.io/StoreAtlas/demo.mp4"><b>Watch the 44-second demo</b></a>
</p>

Each white dot in flight is a sale that passed the checks in silver. Each red dot is a row that silver rejected. The data is synthetic: 12 weeks, 41 stores, 10,783 raw rows, of which silver keeps 9,763 and explains the other 1,020 in `gold_pulse_rejects`.

## How it works

```mermaid
flowchart LR
  S3[(S3)] -->|daily copy| V[Volume]
  V -->|Auto Loader| B[Bronze<br>raw rows]
  B -->|checks, one row per transaction| S[Silver]
  S --> G[Gold<br>events, sales fact, customers]
  B -->|rows silver left out| R[Gold<br>rejects with the reason]
  G --> D[Databricks dashboard]
  G -->|JSON export| P[Globe page]
  R -->|JSON export| P
```

| Path | What it holds |
| --- | --- |
| `synthetic/` | The seeded data generator and its CSV files |
| `ingest/` | The daily copy from S3 to the volume |
| `pipelines/` | The SQL for the bronze, silver and gold tables, and for the pipeline health view |
| `dashboards/` | The Databricks dashboard |
| `showcase/` | The export script and the globe page |
| `integration/` | The integration test and its assertions |
| `terraform/` | The AWS resources, see [its README](terraform/README.md) |
| `transactions/`, `users_dirty.csv` | The original sample datasets, see [Credits](#credits) |

## Run the pipeline

You need the Databricks CLI, logged in with the profile `lakestream`.

1. Generate the data. This writes `stores.csv` and one CSV per week to `synthetic/`. Each week also gets a `_dirty.csv` with 60 broken rows and 25 duplicates for silver to reject.

   ```sh
   python synthetic/generate.py
   ```

2. Upload the files to `/Volumes/workspace/default/lakestream/pulse/`.
3. Deploy the Databricks Asset Bundle and run the pipeline:

   ```sh
   databricks bundle deploy -t dev
   databricks bundle run lakestream_pulse -t dev
   ```

The project started as LakeStream, so the S3 bucket, the volume path and some file names still use that name.

### Load new files from S3

Put the files under `s3://lakestream/pulse/`, in the same layout as the `pulse/` folder of the volume. Then run the daily job, which is also scheduled for 06:00 UTC:

```sh
databricks bundle run daily_ingest -t dev
```

The job has three steps:

1. `ingest/copy_s3.py` copies the files that the volume lacks and skips identical ones. It logs each run to `workspace.default.ingest_run_log`.
2. The pipeline updates.
3. `ingest/create_health_view.py` recreates `gold_pipeline_health`, a view with one row per metric. Only the pipeline owner can query the view, because it reads the event log.

### Dashboard

The same deploy creates the Store Atlas dashboard from `dashboards/store_atlas.lvdash.json`. It runs on the SQL warehouse `Serverless Starter Warehouse`. To use another one, pass `--var warehouse_id=<id>`.

- The sales charts read `gold_pulse_sales_fact`, so the date, store and category filters apply to all of them.
- The pipeline health panel reads `gold_pipeline_health`. The dashboard embeds the owner's credentials, because only the owner can query that view.
- Week-over-week figures group by the calendar `week_start`. Timestamps count as store-local time.

## Run the globe page

The page is static. It needs no token, warehouse or backend, and it computes no totals itself.

1. Export the tables to `showcase/site/data/`, one JSON file per week. The script stops without writing if the bronze, silver, reject and gold counts do not add up. It does not export customer ids.

   ```sh
   python showcase/export.py
   ```

2. Serve the page, then open <http://localhost:8000>:

   ```sh
   python -m http.server -d showcase/site
   ```

3. Commit the JSON. When `showcase/site/` changes on `main`, `.github/workflows/pages.yml` publishes it.

### Controls

- **+** replays the next week.
- **Play** runs the weeks live at 1×, 2×, 5× or 10×, and each sale leaves at its own timestamp. Space pauses. Rows already in the air still land.
- **The chart button** shows and hides the dashboard, the pipeline, the raw rows and the table lineage beside the globe.
- **The globe** turns when you drag it and zooms when you scroll. Click a store to inspect it.

## Test

The offline checks that CI runs on every pull request include these:

```sh
pip install --group dev
coverage run -m pytest
node --test tests/showcase.test.mjs
```

The integration test runs on Databricks:

```sh
python integration/run.py
```

It deploys the `test` target, which writes to the schema `workspace.lakestream_test`. It uploads the hand-counted fixtures in `integration/fixtures/pulse/`, refreshes the whole pipeline and creates the health view. Then it runs every query in `integration/assertions/`. Each query returns one row per violation, and any row fails the run. The test never touches S3 or `workspace.default`, and its copy of `daily_ingest` is paused.

## Credits

The [Data Engineering](https://github.com/AlexTheAnalyst/DatabricksSeries/tree/main/Data%20Engineering) section of Alex The Analyst's DatabricksSeries inspired this project. The datasets in `transactions/` and `users_dirty.csv` come from there, and all credit for them goes to the original author.
