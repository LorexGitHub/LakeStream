-- Every sales fact row and every silver row sits on a store in the store dimension. Returns the offenders.
SELECT
    'gold_pulse_sales_fact' AS dataset,
    f.store_location
FROM gold_pulse_sales_fact AS f
LEFT JOIN pulse_dim_stores AS s ON f.store_location = s.store_location
WHERE s.store_location IS NULL OR f.region IS NULL
UNION ALL
SELECT
    'pulse_transactions_silver',
    t.store_location
FROM pulse_transactions_silver AS t
LEFT JOIN pulse_dim_stores AS s ON t.store_location = s.store_location
WHERE s.store_location IS NULL;
