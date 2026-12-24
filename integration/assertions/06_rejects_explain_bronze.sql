-- Every bronze transaction row is either in silver or in gold_pulse_rejects, and each broken fixture row has the
-- right reason: T006-T009 break one rule each, and the older T002 lost to its correction.
-- Returns one row per violation.
WITH expected AS (
    SELECT * FROM VALUES
    ('T002', 'duplicate'),
    ('T006', 'positive_qty'),
    ('T007', 'amount_math'),
    ('T008', 'known_store'),
    ('T009', 'valid_time') AS expected (transaction_id, reason)
)

SELECT
    coalesce(e.transaction_id, r.transaction_id) AS transaction_id,
    e.reason AS expected_reason,
    r.reason AS actual_reason
FROM expected AS e
FULL OUTER JOIN gold_pulse_rejects AS r ON e.transaction_id = r.transaction_id
WHERE NOT (e.reason <=> r.reason)
UNION ALL
SELECT
    'row_count',
    cast(b.n AS STRING),
    cast(s.n + r.n AS STRING)
FROM (SELECT count(*) AS n FROM pulse_transactions_bronze) AS b
CROSS JOIN (SELECT count(*) AS n FROM pulse_transactions_silver) AS s
CROSS JOIN (SELECT count(*) AS n FROM gold_pulse_rejects) AS r
WHERE b.n <> s.n + r.n;
