-- 01 Staging: typed views over the untouched raw files in data/raw.
-- {raw} is replaced by the pipeline with the path to data/raw.

CREATE OR REPLACE VIEW stg_orders AS
SELECT
    order_id,
    customer_id,
    lower(trim(order_status))                       AS order_status,
    CAST(order_purchase_timestamp AS TIMESTAMP)     AS purchased_at,
    CAST(order_approved_at AS TIMESTAMP)            AS approved_at,
    CAST(order_delivered_carrier_date AS TIMESTAMP) AS carrier_at,
    CAST(order_delivered_customer_date AS TIMESTAMP) AS delivered_at,
    CAST(order_estimated_delivery_date AS DATE)     AS estimated_date
FROM read_csv('{raw}/olist_orders_dataset.csv.gz', header = true, all_varchar = true);

CREATE OR REPLACE VIEW stg_order_items AS
SELECT
    order_id,
    CAST(order_item_id AS INTEGER)            AS order_item_id,
    product_id,
    seller_id,
    CAST(shipping_limit_date AS TIMESTAMP)    AS shipping_limit_at,
    CAST(price AS DECIMAL(12, 2))             AS price,
    CAST(freight_value AS DECIMAL(12, 2))     AS freight_value
FROM read_csv('{raw}/olist_order_items_dataset.csv.gz', header = true, all_varchar = true);

CREATE OR REPLACE VIEW stg_payments AS
SELECT
    order_id,
    CAST(payment_sequential AS INTEGER)       AS payment_sequential,
    lower(trim(payment_type))                 AS payment_type,
    CAST(payment_installments AS INTEGER)     AS payment_installments,
    CAST(payment_value AS DECIMAL(12, 2))     AS payment_value
FROM read_csv('{raw}/olist_order_payments_dataset.csv.gz', header = true, all_varchar = true);

CREATE OR REPLACE VIEW stg_reviews AS
SELECT
    review_id,
    order_id,
    CAST(review_score AS INTEGER)             AS review_score,
    review_comment_title,
    review_comment_message,
    CAST(review_creation_date AS TIMESTAMP)   AS review_created_at,
    CAST(review_answer_timestamp AS TIMESTAMP) AS review_answered_at
FROM read_csv('{raw}/olist_order_reviews_dataset.csv.gz', header = true, all_varchar = true);

CREATE OR REPLACE VIEW stg_customers AS
SELECT
    customer_id,
    customer_unique_id,
    CAST(customer_zip_code_prefix AS INTEGER) AS zip_prefix,
    lower(trim(customer_city))                AS city,
    upper(trim(customer_state))               AS state
FROM read_csv('{raw}/olist_customers_dataset.csv.gz', header = true, all_varchar = true);

CREATE OR REPLACE VIEW stg_sellers AS
SELECT
    seller_id,
    CAST(seller_zip_code_prefix AS INTEGER)   AS zip_prefix,
    lower(trim(seller_city))                  AS city,
    upper(trim(seller_state))                 AS state
FROM read_csv('{raw}/olist_sellers_dataset.csv.gz', header = true, all_varchar = true);

CREATE OR REPLACE VIEW stg_products AS
SELECT
    p.product_id,
    coalesce(p.product_category_name, 'unknown')                         AS category_pt,
    coalesce(t.product_category_name_english, p.product_category_name, 'unknown') AS category,
    CAST(p.product_weight_g AS DOUBLE)        AS weight_g,
    CAST(p.product_length_cm AS DOUBLE)       AS length_cm,
    CAST(p.product_height_cm AS DOUBLE)       AS height_cm,
    CAST(p.product_width_cm AS DOUBLE)        AS width_cm,
    CAST(p.product_photos_qty AS INTEGER)     AS photos_qty
FROM read_csv('{raw}/olist_products_dataset.csv.gz', header = true, all_varchar = true) p
LEFT JOIN read_csv('{raw}/product_category_name_translation.csv.gz', header = true, all_varchar = true) t
    USING (product_category_name);

CREATE OR REPLACE VIEW stg_geolocation AS
SELECT
    CAST(geolocation_zip_code_prefix AS INTEGER) AS zip_prefix,
    CAST(geolocation_lat AS DOUBLE)              AS lat,
    CAST(geolocation_lng AS DOUBLE)              AS lng,
    lower(trim(geolocation_city))                AS city,
    upper(trim(geolocation_state))               AS state
FROM read_csv('{raw}/olist_geolocation_dataset.csv.gz', header = true, all_varchar = true);
