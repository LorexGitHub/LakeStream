-- LakeStream Pulse: streaming tables and materialized views (Databricks SQL)
-- Run each statement in a SQL warehouse; Databricks manages the refreshes.
-- Source: synthetic data from synthetic/generate.py, uploaded to the volume below.
-- Upload users_dirty.csv to pulse/users/ as well.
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

-- Bronze: raw users, one row per CSV line. Expects users_dirty.csv in the pulse/users/ folder.
CREATE OR REFRESH STREAMING TABLE workspace.default.pulse_users_bronze
COMMENT 'Raw users, ingested incrementally from the pulse volume folder'
AS SELECT *, _metadata.file_name AS source_file
FROM STREAM read_files(
  '/Volumes/workspace/default/lakestream/pulse/users/',
  format => 'csv', header => true, schema => '
    user_id STRING, first_name STRING, last_name STRING, email STRING,
    signup_date STRING, country STRING, referral_source STRING'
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

-- Silver: one row per user. signup_date arrives as M/d/yy or M.d.yy; duplicate users keep their latest signup.
CREATE OR REFRESH MATERIALIZED VIEW workspace.default.pulse_users_silver (
  CONSTRAINT valid_id       EXPECT (user_id IS NOT NULL)                          ON VIOLATION DROP ROW,
  CONSTRAINT valid_signup   EXPECT (signup_date IS NOT NULL)                      ON VIOLATION DROP ROW,
  CONSTRAINT known_country  EXPECT (country IN ('US', 'UK', 'AU', 'CA', 'DE'))
)
COMMENT 'Cleaned users, one row per user_id'
AS SELECT * FROM (
  SELECT
    trim(user_id) AS user_id,
    initcap(trim(first_name)) AS first_name,
    initcap(trim(last_name)) AS last_name,
    lower(trim(email)) AS email,
    coalesce(try_to_date(trim(signup_date), 'M/d/yy'), try_to_date(trim(signup_date), 'M.d.yy')) AS signup_date,
    upper(trim(country)) AS country,
    lower(trim(referral_source)) AS referral_source
  FROM workspace.default.pulse_users_bronze
)
QUALIFY row_number() OVER (PARTITION BY user_id ORDER BY signup_date DESC NULLS LAST) = 1
    AND row_number() OVER (PARTITION BY email ORDER BY signup_date DESC NULLS LAST) = 1;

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

-- Gold: daily trend by region and category, for the dashboard.
CREATE OR REFRESH MATERIALIZED VIEW workspace.default.gold_pulse_daily_sales
COMMENT 'Orders, units and revenue per day, region and category'
AS SELECT CAST(t.transaction_ts AS DATE) AS sale_date, s.region, t.category,
          count(*) AS orders, sum(t.quantity) AS units, sum(t.total_amount) AS revenue
FROM workspace.default.pulse_transactions_silver t
JOIN workspace.default.pulse_dim_stores s USING (store_location)
GROUP BY ALL;

-- Gold: one row per customer with lifetime spend and user attributes.
CREATE OR REFRESH MATERIALIZED VIEW workspace.default.gold_pulse_customers
COMMENT 'Lifetime orders and revenue per customer, with country and referral source'
AS SELECT t.customer_id, u.country, u.referral_source, u.signup_date,
          count(*) AS orders, sum(t.total_amount) AS revenue,
          min(t.transaction_ts) AS first_purchase_ts, max(t.transaction_ts) AS last_purchase_ts
FROM workspace.default.pulse_transactions_silver t
LEFT JOIN workspace.default.pulse_users_silver u ON t.customer_id = u.user_id
GROUP BY t.customer_id, u.country, u.referral_source, u.signup_date;
