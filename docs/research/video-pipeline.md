# What the video's pipeline builds

Research for issue #2. Source video: Alex The Analyst, "Full End-to-End Data Engineering Project in Databricks" (https://www.youtube.com/watch?v=SSz7HiyQN1M). It runs 23:51 and was published 2026-04-21.

## Sources

- **[T] Video transcript.** YouTube's auto-generated English captions, pulled with `youtube-transcript-api`. Timestamps below are `[m:ss]` into the video.
- **[M] Video metadata.** The YouTube page and oEmbed: title, description, chapters. Chapters: Project overview (0:00), Ingesting data (2:08), Building the ETL pipeline (6:35), Automating the workflow (14:06), Verification and conclusion (20:11). The description links the data repo.
- **[R] Data repo.** https://github.com/AlexTheAnalyst/DatabricksSeries/tree/main/Data%20Engineering. It holds only CSVs (`transactions_2025_01_06/13/20/27.csv` and `users_dirty.csv`). There are **no notebooks or code**, so the generated pipeline code itself is not published.
- **[D] Local data profiling.** Profiled the copies in this repo (`transactions/`, `users_dirty.csv`).

Labels: **Confirmed** means the transcript or metadata states it. **Inferred** means it comes from the data or from Databricks behaviour and the video does not show it.

## Pipeline stages

### 0. Setup (Confirmed [T])
- Uses an S3 bucket connected in an earlier video of the series. That bucket now has a `transactions/` folder [0:45–1:26].
- A custom schema `end_to_end` inside the `data_engineering` catalog. The transcript spells the table "dataengineering.end-to-end.transactions" [2:41, 21:15].
- The video is the 4th in a series (ingestion, then ETL pipelines, then jobs) and combines all three [0:12–0:37].

### 1. Ingestion: scheduled S3 to streaming table (Confirmed [T])
- Data Ingestion, then Amazon S3, then the `transactions` **folder** is selected rather than a single file [3:05–3:38].
- The ingestion is **scheduled every 30 minutes**, starting at minute 0 past the hour [3:54–4:27].
- It creates a **streaming table** `data_engineering.end_to_end.transactions` [5:00–5:14]. The first load is 150 rows (3 files x 50) [5:35–5:42].
- Databricks creates and manages a streaming pipeline for this table automatically [5:57–6:27].
- Inferred: this UI flow is backed by Auto Loader / `read_files` incremental ingestion, so only new files get picked up.

### 2. ETL pipeline (Lakeflow Declarative Pipeline), generated with Genie Code (Confirmed [T])
- The user creates a new ETL pipeline and prompts Genie Code with roughly this: "for the transactions table, create a bronze-to-silver transformation… clean this data set… then a silver-to-gold transformation… track daily transactions in that gold table" [6:35–8:42].
- The proposed architecture has three Python files [9:22–10:01]:

| Layer | File / table | What it does (as stated in video) |
|---|---|---|
| Bronze | `transactions.py` gives `bronze_transactions` | Reads the raw streaming table as is |
| Silver | `silver_transactions_clean` | Trims whitespace, standardizes capitalization, removes duplicate spaces, filters out null transaction IDs and negative quantities/amounts, adds **data quality expectations** |
| Gold | `gold_daily_transactions_summary.py` gives `gold_daily_transactions_summary` | A group-by aggregation into daily metrics |

- On code review he notes `regexp_replace`, trimming and proper case [11:29–11:43]. The gold layer is "just using a group by" [11:26]. The gold table is described as a materialized view [12:45].
- A **dry run** fails, Genie Code fixes the error, and the second dry run passes [12:09–13:18]. The exact error is not stated.
- The pipeline is renamed "end to end ETL pipeline" [13:26–13:42].
- **Gotcha shown in the video:** the first real run wrote the tables to `workspace.default`, the pipeline's default catalog/schema. He changes the default to `data_engineering.end_to_end` and recommends fully qualified table names in every file [17:08–18:04].

### 3. Orchestration: job with a table-update trigger (Confirmed [T])
- A Job is created with a single pipeline task that runs the end-to-end ETL pipeline. It was first named "end to end ETL pipeline", then renamed "job to run end to end pipeline" [14:13–15:52].
- The trigger type is **Table update** on `data_engineering.end_to_end.transactions` [14:40–15:25]. Notifications, retries and metric thresholds are mentioned as optional (covered in the previous lesson).
- Chain: a new file lands in S3, the 30-minute ingestion updates the streaming table, the table update triggers the job, and the job runs bronze, silver and gold [4:02–4:16, 15:17–15:27].

### 4. Verification and outputs (Confirmed [T])
- A manual run completes all three tables. `silver_transactions_clean` has 150 rows and a clean `product_name`. Bronze "looks terrible". Gold has **21 rows** [16:44–19:56].
- He uploads `transactions_2025_01_27.csv` to S3. The next scheduled ingestion picks it up, the job fires automatically, and silver has **200 rows** while gold has **28 rows** [20:11–22:48].
- Final outputs are three tables in `data_engineering.end_to_end`: bronze_transactions, silver_transactions_clean and gold_daily_transactions_summary. A notebook with the count queries is also created.
- He stops the schedule afterwards because running it indefinitely is "nuts" [22:11].

## users_dirty.csv
- **Confirmed [T]:** it lives in the same bucket and was used "for the one time" in an earlier video [1:01, 3:20–3:24]. **This video's pipeline does not ingest or clean it.** It only processes `transactions_*.csv`.
- Inferred [D], in case we extend the project. 50 data rows, no blanks. Problems found:
  - `USR_1009` appears twice. One copy has a malformed date `2.29.24`, the other `2/29/24`. Needs dedup on `user_id`.
  - `signup_date` is in `M/D/YY` text format and needs parsing to a DATE. Watch the dot-separated outlier.
  - `country` (AU/CA/DE/UK/US) and `referral_source` (5 values) are clean.

## Transactions data: cleaning required (Inferred [D])
Columns: `transaction_id, transaction_date, customer_id, product_id, product_name, category, quantity, unit_price, total_amount, store_location, payment_method`.
- **`product_name` is the "horrible column"** he points to [1:49]. 15 product IDs appear under 80 distinct spellings, with leading/trailing spaces, double inner spaces and mixed case (e.g. `'  Wireless Mouse  '`, `' WIRELESS MOUSE '`, `'wireless  mouse'`). The fix is trim plus `regexp_replace('\\s+',' ')` plus `initcap`. This matches what the video says the silver code does. Caveat: `initcap` makes "T-shirt" out of "T-Shirt".
- Inferred alternative: map `product_name` from `product_id` for canonical names.
- Other columns are clean in the local sample: no nulls, no duplicate `transaction_id`, `quantity*unit_price = total_amount` on every row, and 6 stores, 5 payment methods and 8 categories with consistent spellings. The null/negative filters and expectations are defensive and do not drop any rows here (150 in, 150 out, matching [T]).
- `transaction_date` is a `YYYY-MM-DD HH:MM:SS` string and should be cast to a timestamp.
- Gold grain: the local files cover 21 distinct dates (2025-01-06 to 2025-01-26), and gold had 21 rows. With week 4 (7 more days) it had 28. That fits **one row per day**. The exact metric columns are not readable from the transcript. Likely candidates (inferred): transaction count, total quantity, total revenue, average order value.
- **Note:** this repo lacks `transactions_2025_01_27.csv`, which is in the upstream repo [R] and is the file used for the incremental demo.

## Open questions
- The exact generated code (expectation names and rules, gold columns) is not published anywhere we found. It is only visible on screen in the video.
