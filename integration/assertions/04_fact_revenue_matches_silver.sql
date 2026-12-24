-- Fact revenue, orders and units add up to silver and to the hand-counted fixture total (126.00), and the fact has
-- one row per date x store x product x payment method.
-- Returns one row per measure that differs.
WITH silver AS (
    SELECT
        count(*) AS orders,
        sum(quantity) AS units,
        sum(total_amount) AS revenue
    FROM pulse_transactions_silver
),

fact AS (
    SELECT
        sum(orders) AS orders,
        sum(units) AS units,
        sum(revenue) AS revenue
    FROM gold_pulse_sales_fact
)

SELECT
    'orders' AS measure,
    silver.orders AS silver_value,
    fact.orders AS fact_value
FROM silver CROSS JOIN fact
WHERE silver.orders <> fact.orders
UNION ALL
SELECT
    'units',
    silver.units,
    fact.units
FROM silver CROSS JOIN fact
WHERE silver.units <> fact.units
UNION ALL
SELECT
    'revenue',
    silver.revenue,
    fact.revenue
FROM silver CROSS JOIN fact
WHERE silver.revenue <> fact.revenue
UNION ALL
SELECT
    'revenue_vs_fixture_total',
    126.00,
    fact.revenue
FROM fact
WHERE fact.revenue <> 126.00
UNION ALL
SELECT
    'duplicate_grain_rows',
    0,
    count(*) - count(DISTINCT sale_date, store_location, product_id, payment_method)
FROM gold_pulse_sales_fact
HAVING count(*) <> count(DISTINCT sale_date, store_location, product_id, payment_method);
