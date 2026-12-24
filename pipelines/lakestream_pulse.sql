-- Store Atlas Pulse: streaming tables and materialized views (Databricks SQL)
-- Deployed as a declarative pipeline by the Databricks Asset Bundle (databricks.yml).
-- Source: synthetic data from synthetic/generate.py, uploaded to the volume below.
-- Upload users_dirty.csv to pulse/users/ as well.
-- ${source_root} is the pipeline setting source_root (databricks.yml): the pulse folder, or the test fixtures.
-- Tables land in the pipeline's catalog and schema (see databricks.yml); names here stay unqualified.

-- Bronze: Auto Loader picks up each new weekly CSV once. Every column stays a STRING on purpose,
-- so typing happens in silver; unexpected columns and malformed values land in _rescued_data.
CREATE OR REFRESH STREAMING TABLE pulse_transactions_bronze
COMMENT 'Raw synthetic transactions, ingested incrementally from the pulse volume folder'
AS SELECT *,
  _metadata.file_path AS source_file,
  _metadata.file_modification_time AS file_modified_at,
  current_timestamp() AS ingested_at
FROM STREAM read_files(
  '${source_root}/transactions/',
  format => 'csv', header => true, rescuedDataColumn => '_rescued_data', schema => '
    transaction_id STRING, transaction_date STRING, customer_id STRING, product_id STRING,
    product_name STRING, category STRING, quantity STRING, unit_price STRING,
    total_amount STRING, store_location STRING, payment_method STRING'
);

-- Bronze: raw users, one row per CSV line. Expects users_dirty.csv in the pulse/users/ folder.
CREATE OR REFRESH STREAMING TABLE pulse_users_bronze
COMMENT 'Raw users, ingested incrementally from the pulse volume folder'
AS SELECT *,
  _metadata.file_path AS source_file,
  _metadata.file_modification_time AS file_modified_at,
  current_timestamp() AS ingested_at
FROM STREAM read_files(
  '${source_root}/users/',
  format => 'csv', header => true, rescuedDataColumn => '_rescued_data', schema => '
    user_id STRING, first_name STRING, last_name STRING, email STRING,
    signup_date STRING, country STRING, referral_source STRING'
);

-- Store dimension: coordinates and region for the map.
CREATE OR REFRESH MATERIALIZED VIEW pulse_dim_stores
COMMENT 'One row per store with coordinates and region'
AS SELECT store_location, CAST(longitude AS DOUBLE) AS longitude, CAST(latitude AS DOUBLE) AS latitude, region
FROM read_files('${source_root}/stores.csv', format => 'csv', header => true);

-- Silver step 1: typed and checked, one row per bronze row that passes. Rows that break a rule
-- are dropped and counted in the event log. Stores are checked against the store dimension.
CREATE OR REFRESH STREAMING TABLE pulse_transactions_validated (
  CONSTRAINT valid_id      EXPECT (transaction_id IS NOT NULL)        ON VIOLATION DROP ROW,
  CONSTRAINT valid_time    EXPECT (transaction_ts IS NOT NULL)        ON VIOLATION DROP ROW,
  CONSTRAINT positive_qty  EXPECT (quantity > 0)                      ON VIOLATION DROP ROW,
  CONSTRAINT amount_math   EXPECT (abs(total_amount - quantity * unit_price) < 0.01) ON VIOLATION DROP ROW,
  CONSTRAINT known_store   EXPECT (region IS NOT NULL)                ON VIOLATION DROP ROW
)
COMMENT 'Typed transactions that pass every rule; may hold several versions of one transaction_id'
AS SELECT
  trim(b.transaction_id) AS transaction_id,
  try_to_timestamp(b.transaction_date, 'yyyy-MM-dd HH:mm:ss') AS transaction_ts,
  b.customer_id,
  b.product_id,
  initcap(regexp_replace(trim(b.product_name), '\\s+', ' ')) AS product_name,
  b.category,
  try_cast(b.quantity AS INT) AS quantity,
  try_cast(b.unit_price AS DECIMAL(10,2)) AS unit_price,
  try_cast(b.total_amount AS DECIMAL(12,2)) AS total_amount,
  trim(b.store_location) AS store_location,
  s.region,
  b.payment_method,
  b._rescued_data IS NOT NULL AS has_rescued_data,
  b.source_file,
  b.file_modified_at,
  b.ingested_at
FROM STREAM pulse_transactions_bronze b
LEFT JOIN pulse_dim_stores s ON trim(b.store_location) = s.store_location;

-- Silver step 2: one row per transaction_id. A correction arrives as a new file; the version
-- from the newest file wins, so a corrected transaction is never counted twice.
CREATE OR REFRESH MATERIALIZED VIEW pulse_transactions_silver
COMMENT 'Cleaned transactions, one row per transaction_id (latest file wins)'
AS SELECT * FROM pulse_transactions_validated
QUALIFY row_number() OVER (
  PARTITION BY transaction_id ORDER BY file_modified_at DESC, source_file DESC, ingested_at DESC) = 1;

-- Silver: one row per user_id. signup_date arrives as M/d/yy or M.d.yy. users is a snapshot file,
-- so the row from the newest file wins; within one file the latest valid signup wins.
CREATE OR REFRESH MATERIALIZED VIEW pulse_users_silver (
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
    lower(trim(referral_source)) AS referral_source,
    file_modified_at,
    ingested_at
  FROM pulse_users_bronze
)
QUALIFY row_number() OVER (
  PARTITION BY user_id ORDER BY file_modified_at DESC, ingested_at DESC, signup_date DESC NULLS LAST) = 1;

-- Gold: one row per transaction with its map position. Store Atlas Pulse reads this table.
CREATE OR REFRESH MATERIALIZED VIEW gold_pulse_events
COMMENT 'Map feed for Store Atlas Pulse: transactions joined to store geography'
AS SELECT t.transaction_ts, t.store_location, t.region, s.longitude, s.latitude,
          t.category, t.product_name, t.total_amount
FROM pulse_transactions_silver t
JOIN pulse_dim_stores s USING (store_location);

-- Gold: sales fact for the dashboard. Grain: sale_date x store x product x payment method.
-- orders, units and revenue are additive, so any coarser rollup is a plain SUM.
-- product_name and category follow the product's newest transaction, so a renamed product stays one row.
CREATE OR REFRESH MATERIALIZED VIEW gold_pulse_sales_fact
COMMENT 'Orders, units and revenue per day, store, product and payment method'
AS SELECT
    t.store_location,
    t.product_id,
    t.payment_method,
    cast(t.transaction_ts AS DATE) AS sale_date,
    cast(date_trunc('WEEK', t.transaction_ts) AS DATE) AS week_start,
    any_value(t.region) AS region,
    max_by(t.product_name, t.transaction_ts) AS product_name,
    max_by(t.category, t.transaction_ts) AS category,
    count(*) AS orders,
    sum(t.quantity) AS units,
    sum(t.total_amount) AS revenue
FROM pulse_transactions_silver AS t
GROUP BY ALL;

-- Gold: one row per customer with lifetime spend and user attributes.
CREATE OR REFRESH MATERIALIZED VIEW gold_pulse_customers
COMMENT 'Lifetime orders and revenue per customer, with country and referral source'
AS SELECT t.customer_id, u.country, u.referral_source, u.signup_date,
          count(*) AS orders, sum(t.total_amount) AS revenue,
          min(t.transaction_ts) AS first_purchase_ts, max(t.transaction_ts) AS last_purchase_ts
FROM pulse_transactions_silver t
LEFT JOIN pulse_users_silver u ON t.customer_id = u.user_id
GROUP BY t.customer_id, u.country, u.referral_source, u.signup_date;

-- Gold: every bronze transaction row that silver left out, with the first rule it broke. The CASE repeats the
-- expectations of pulse_transactions_validated, because an expectation drops a row without keeping it.
-- 'duplicate' is a row that passed the rules but lost to a newer version of its transaction_id.
-- bronze rows = silver rows + rows here (integration/assertions/06_rejects_explain_bronze.sql).
-- Raw values stay STRING; region is NULL when the store is unknown.
CREATE OR REFRESH MATERIALIZED VIEW gold_pulse_rejects
COMMENT 'Transaction rows rejected on the way to silver, with the reason'
AS
WITH checked AS (
    SELECT
        b.transaction_id,
        b.transaction_date,
        b.product_name,
        b.category,
        b.quantity,
        b.total_amount,
        b.store_location,
        s.region,
        b.source_file,
        CASE
            WHEN b.transaction_id IS null THEN 'valid_id'
            WHEN try_to_timestamp(b.transaction_date, 'yyyy-MM-dd HH:mm:ss') IS null THEN 'valid_time'
            WHEN NOT coalesce(try_cast(b.quantity AS INT) > 0, false) THEN 'positive_qty'
            WHEN
                NOT coalesce(
                    abs(
                        try_cast(b.total_amount AS DECIMAL(12, 2))
                        - try_cast(b.quantity AS INT) * try_cast(b.unit_price AS DECIMAL(10, 2))
                    ) < 0.01,
                    false
                )
                THEN 'amount_math'
            WHEN s.region IS null THEN 'known_store'
        END AS reason
    FROM pulse_transactions_bronze AS b
    LEFT JOIN pulse_dim_stores AS s ON trim(b.store_location) = s.store_location
),

superseded AS (
    SELECT
        transaction_id,
        date_format(transaction_ts, 'yyyy-MM-dd HH:mm:ss') AS transaction_date,
        product_name,
        category,
        cast(quantity AS STRING) AS quantity,
        cast(total_amount AS STRING) AS total_amount,
        store_location,
        region,
        source_file,
        'duplicate' AS reason
    FROM pulse_transactions_validated
    QUALIFY row_number() OVER (
        PARTITION BY transaction_id
        ORDER BY file_modified_at DESC, source_file DESC, ingested_at DESC
    ) > 1
)

SELECT * FROM checked
WHERE reason IS NOT null
UNION ALL
SELECT * FROM superseded;
