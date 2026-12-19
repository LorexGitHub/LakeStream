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
2. Upload them to `/Volumes/workspace/default/lakestream/pulse/` and run `pipelines/lakestream_pulse.sql` in a SQL warehouse: Auto Loader bronze, silver with data quality expectations, and the `gold_pulse_events` map feed.
3. `python pulse/build.py` reads `gold_pulse_events` with your Databricks CLI login and writes `pulse/index.html`. Open it in a browser.
