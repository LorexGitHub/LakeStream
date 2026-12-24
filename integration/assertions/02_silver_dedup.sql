-- Silver has one row per transaction_id, and the corrected T002 (newest file) wins.
-- Users have one row per user_id, and no email belongs to two users. Returns one row per violation.
SELECT
    transaction_id,
    count(*) AS copies
FROM pulse_transactions_silver
GROUP BY transaction_id
HAVING count(*) > 1
UNION ALL
SELECT
    transaction_id,
    quantity
FROM pulse_transactions_silver
WHERE transaction_id = 'T002' AND quantity <> 2
UNION ALL
SELECT
    'users:' || user_id,
    count(*)
FROM pulse_users_silver
GROUP BY user_id
HAVING count(*) > 1
UNION ALL
SELECT
    'email:' || email,
    count(DISTINCT user_id)
FROM pulse_users_silver
GROUP BY email
HAVING count(DISTINCT user_id) > 1;
