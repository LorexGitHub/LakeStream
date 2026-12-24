-- Gold: pipeline health for the dashboard, one row per metric (decision: LorexGitHub/LakeStream#10).
-- A plain view, created by the job after the pipeline update (not inside the pipeline), because a pipeline
-- table that reads its own event log would only ever show the previous run.
-- Sources: the pulse_* tables and the pipeline event log. Unqualified names resolve in the catalog and schema
-- the job task selects (USE CATALOG / USE SCHEMA from the bundle variables).
-- Databricks only lets the pipeline owner query a view over event_log(), so dashboards must run as the owner.
CREATE OR REPLACE VIEW gold_pipeline_health
COMMENT 'Pipeline health metrics: metric name, numeric value, note text and the time the value refers to'
AS
WITH ingest AS (
    SELECT
        max(ingested_at) AS last_ingest_at,
        count(*) AS bronze_rows,
        count(DISTINCT source_file) AS files_loaded
    FROM pulse_transactions_bronze
),

rescued AS (
    SELECT count_if(has_rescued_data) AS rescued_rows
    FROM pulse_transactions_validated
),

log_events AS (
    SELECT
        timestamp,
        details
    FROM event_log(table (pulse_transactions_validated))
),

-- One row per dataset and expectation per update; failed_records is what the rule rejected.
-- The event log names datasets in full (catalog.schema.table); keep only the table name.
expectations AS (
    SELECT
        log_events.timestamp,
        e.name AS expectation,
        e.failed_records,
        substring_index(e.dataset, '.', -1) AS dataset
    FROM log_events
        LATERAL VIEW explode(
            from_json(
                details:flow_progress.data_quality.expectations,
                'array<struct<name:string, dataset:string, failed_records:bigint>>'
            )
        ) ex AS e
),

-- The streaming silver table only sees new files each update, so its failures add up over updates.
-- The users view is recomputed in full each update, so only its latest update counts.
-- Streaming totals run from the start of the event log: a full refresh of the table counts its rows again.
-- Warn-only expectations keep the row, so they are reported as warned_rows, not dropped_rows.
dropped AS (
    SELECT
        dataset,
        expectation,
        sum(failed_records) AS failed_records,
        max(timestamp) AS as_of
    FROM expectations
    WHERE dataset = 'pulse_transactions_validated'
    GROUP BY dataset, expectation
    UNION ALL
    SELECT
        dataset,
        expectation,
        max_by(failed_records, timestamp) AS failed_records,
        max(timestamp) AS as_of
    FROM expectations
    WHERE dataset <> 'pulse_transactions_validated'
    GROUP BY dataset, expectation
),

last_update AS (
    SELECT
        max_by(details:update_progress.state, timestamp) AS run_state,
        max(timestamp) AS as_of
    FROM log_events
    WHERE details:update_progress.state IS NOT NULL
)

SELECT
    'last_ingest' AS metric,
    cast(unix_timestamp(last_ingest_at) AS DOUBLE) AS metric_value,
    cast(NULL AS STRING) AS note,
    last_ingest_at AS as_of
FROM ingest
UNION ALL
SELECT
    'freshness_hours' AS metric,
    round((unix_timestamp(current_timestamp()) - unix_timestamp(last_ingest_at)) / 3600, 2) AS metric_value,
    NULL AS note,
    current_timestamp() AS as_of
FROM ingest
UNION ALL
SELECT
    'files_loaded' AS metric,
    cast(files_loaded AS DOUBLE) AS metric_value,
    NULL AS note,
    last_ingest_at AS as_of
FROM ingest
UNION ALL
SELECT
    'rows_bronze' AS metric,
    cast(bronze_rows AS DOUBLE) AS metric_value,
    NULL AS note,
    last_ingest_at AS as_of
FROM ingest
UNION ALL
SELECT
    'rows_silver' AS metric,
    cast(count(*) AS DOUBLE) AS metric_value,
    NULL AS note,
    current_timestamp() AS as_of
FROM pulse_transactions_silver
UNION ALL
SELECT
    'rows_gold' AS metric,
    cast(count(*) AS DOUBLE) AS metric_value,
    NULL AS note,
    current_timestamp() AS as_of
FROM gold_pulse_events
UNION ALL
SELECT
    'rescued_rows' AS metric,
    cast(rescued_rows AS DOUBLE) AS metric_value,
    NULL AS note,
    current_timestamp() AS as_of
FROM rescued
UNION ALL
SELECT
    concat(if(expectation IN ('known_country'), 'warned_rows.', 'dropped_rows.'), dataset, '.', expectation) AS metric,
    cast(failed_records AS DOUBLE) AS metric_value,
    if(
        dataset = 'pulse_transactions_validated', 'cumulative over the event log', 'latest update'
    ) AS note,
    as_of
FROM dropped
UNION ALL
SELECT
    'last_run_status' AS metric,
    cast(run_state = 'COMPLETED' AS INT) AS metric_value,
    run_state AS note,
    as_of
FROM last_update
