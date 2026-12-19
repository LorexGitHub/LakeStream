-- LakeStream Pulse: streaming tables and materialized views (Databricks SQL)
-- Run each statement in a SQL warehouse; Databricks manages the refreshes.
-- Source: synthetic data from synthetic/generate.py, uploaded to the volume below.
-- Writes pulse_* tables to workspace.default, apart from the video-data pipeline.

-- Bronze: Auto Loader picks up each new weekly CSV once.
CREATE OR REFRESH STREAMING TABLE workspace.default.pulse_transactions_bronze
COMMENT 'Raw synthetic transactions, ingested incrementally from the pulse volume folder'
AS SELECT *, _metadata.file_name AS source_file
FROM STREAM read_files(
  '/Volumes/workspace/default/lakestream/pulse/transactions/',
  format => 'csv', header => true, schema => '
    transaction_id STRING, transaction_date STRING, customer_id STRING, product_id STRING,
    product_name STRING, category STRING, quantity STRING, unit_price STRING,
    total_amount STRING, store_location STRING, payment_method STRING'
);

-- Silver: typed and checked. Rows that break a rule are dropped and counted in the event log.
CREATE OR REFRESH STREAMING TABLE workspace.default.pulse_transactions_silver (
  CONSTRAINT valid_id      EXPECT (transaction_id IS NOT NULL)        ON VIOLATION DROP ROW,
  CONSTRAINT valid_time    EXPECT (transaction_ts IS NOT NULL)        ON VIOLATION DROP ROW,
  CONSTRAINT positive_qty  EXPECT (quantity > 0)                      ON VIOLATION DROP ROW,
  CONSTRAINT amount_math   EXPECT (abs(total_amount - quantity * unit_price) < 0.01) ON VIOLATION DROP ROW,
  CONSTRAINT known_store   EXPECT (store_location IS NOT NULL)        ON VIOLATION DROP ROW
)
COMMENT 'Cleaned synthetic transactions'
AS SELECT
  transaction_id,
  try_to_timestamp(transaction_date, 'yyyy-MM-dd HH:mm:ss') AS transaction_ts,
  customer_id,
  product_id,
  initcap(regexp_replace(trim(product_name), '\\s+', ' ')) AS product_name,
  category,
  try_cast(quantity AS INT) AS quantity,
  try_cast(unit_price AS DECIMAL(10,2)) AS unit_price,
  try_cast(total_amount AS DECIMAL(12,2)) AS total_amount,
  trim(store_location) AS store_location,
  payment_method,
  source_file
FROM STREAM workspace.default.pulse_transactions_bronze;

-- Store dimension: coordinates and region for the map.
CREATE OR REFRESH MATERIALIZED VIEW workspace.default.pulse_dim_stores
COMMENT 'One row per store with coordinates and region'
AS SELECT store_location, CAST(longitude AS DOUBLE) AS longitude, CAST(latitude AS DOUBLE) AS latitude, region
FROM read_files('/Volumes/workspace/default/lakestream/pulse/stores.csv', format => 'csv', header => true);

-- Gold: one row per transaction with its map position. LakeStream Pulse reads this table.
CREATE OR REFRESH MATERIALIZED VIEW workspace.default.gold_pulse_events
COMMENT 'Map feed for LakeStream Pulse: transactions joined to store geography'
AS SELECT t.transaction_ts, t.store_location, s.region, s.longitude, s.latitude,
          t.category, t.product_name, t.total_amount
FROM workspace.default.pulse_transactions_silver t
JOIN workspace.default.pulse_dim_stores s USING (store_location);

-- Gold: revenue by region and store, for the dashboard.
CREATE OR REFRESH MATERIALIZED VIEW workspace.default.gold_pulse_store_sales
COMMENT 'Revenue, orders and average order value per store'
AS SELECT s.region, t.store_location, count(*) AS orders,
          sum(t.total_amount) AS revenue, round(avg(t.total_amount), 2) AS avg_order_value
FROM workspace.default.pulse_transactions_silver t
JOIN workspace.default.pulse_dim_stores s USING (store_location)
GROUP BY s.region, t.store_location;
