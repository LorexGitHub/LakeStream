-- gold_pipeline_health exists and reports the fixture run: counts, files, a completed update,
-- with one row per metric and no NULL values.
-- Returns one row per metric that is missing, NULL or wrong. (Dropped-row metrics are cumulative over the
-- event log, so they are not pinned here.)
WITH expected AS (
    SELECT * FROM VALUES
    ('rows_bronze', 12.0),
    ('rows_silver', 7.0),
    ('rows_gold', 7.0),
    ('files_loaded', 2.0),
    ('last_run_status', 1.0) AS expected (metric, expected_value)
)

SELECT
    expected.metric,
    expected.expected_value,
    h.metric_value
FROM expected
LEFT JOIN gold_pipeline_health AS h ON expected.metric = h.metric
WHERE h.metric_value IS NULL OR h.metric_value <> expected.expected_value
UNION ALL
SELECT
    'any dropped_rows metric',
    1.0,
    count(*)
FROM gold_pipeline_health
WHERE metric LIKE 'dropped_rows.%'
HAVING count(*) = 0
UNION ALL
SELECT
    metric,
    1.0,
    count(*)
FROM gold_pipeline_health
GROUP BY metric
HAVING count(*) > 1 OR count(metric_value) = 0;
