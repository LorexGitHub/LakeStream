-- Row counts per layer for the fixtures in integration/fixtures/pulse. Returns one row per wrong count.
-- Bronze keeps all 12 lines; silver step 1 drops T006 (quantity), T007 (amount), T008 (store), T009 (time);
-- silver step 2 keeps one version of T002.
SELECT
    layer,
    actual,
    expected
FROM (
    SELECT 'bronze_transactions' AS layer, count(*) AS actual, 12 AS expected FROM pulse_transactions_bronze
    UNION ALL
    SELECT 'bronze_users', count(*), 4 FROM pulse_users_bronze
    UNION ALL
    SELECT 'dim_stores', count(*), 3 FROM pulse_dim_stores
    UNION ALL
    SELECT 'silver_validated', count(*), 8 FROM pulse_transactions_validated
    UNION ALL
    SELECT 'silver_transactions', count(*), 7 FROM pulse_transactions_silver
    UNION ALL
    SELECT 'silver_users', count(*), 3 FROM pulse_users_silver
    UNION ALL
    SELECT 'gold_events', count(*), 7 FROM gold_pulse_events
    UNION ALL
    SELECT 'gold_sales_fact', count(*), 7 FROM gold_pulse_sales_fact
    UNION ALL
    SELECT 'gold_customers', count(*), 4 FROM gold_pulse_customers
)
WHERE actual <> expected;
