-- 02 Star schema, following the design in notebook 03:
-- four facts at their own grain and five shared dimensions.
-- Facts are never joined to each other at row level; aggregate first.

CREATE OR REPLACE TABLE dim_date AS
SELECT
    CAST(strftime(d, '%Y%m%d') AS INTEGER) AS date_key,
    CAST(d AS DATE)                        AS full_date,
    year(d)                                AS year,
    quarter(d)                             AS quarter,
    month(d)                               AS month,
    strftime(d, '%b')                      AS month_name,
    CAST(strftime(d, '%Y-%m-01') AS DATE)  AS month_start,
    weekofyear(d)                          AS week_of_year,
    dayofweek(d)                           AS day_of_week,
    strftime(d, '%a')                      AS day_name,
    dayofweek(d) IN (0, 6)                 AS is_weekend
FROM range(DATE '2016-09-01', DATE '2018-12-31', INTERVAL 1 DAY) t(d);

-- One member per ZIP prefix: most common city and state, median coordinates.
CREATE OR REPLACE TABLE dim_geography AS
SELECT
    row_number() OVER (ORDER BY zip_prefix) AS geography_key,
    zip_prefix,
    mode(city)    AS city,
    mode(state)   AS state,
    median(lat)   AS latitude,
    median(lng)   AS longitude
FROM stg_geolocation
GROUP BY zip_prefix;

-- Customer = customer_unique_id (one person across orders); location from their latest order.
CREATE OR REPLACE TABLE dim_customer AS
WITH latest AS (
    SELECT c.*, o.purchased_at,
           row_number() OVER (PARTITION BY c.customer_unique_id ORDER BY o.purchased_at DESC) AS rn
    FROM stg_customers c
    JOIN stg_orders o USING (customer_id)
)
SELECT
    row_number() OVER (ORDER BY customer_unique_id) AS customer_key,
    customer_unique_id,
    city,
    state,
    zip_prefix
FROM latest
WHERE rn = 1;

CREATE OR REPLACE TABLE dim_product AS
SELECT row_number() OVER (ORDER BY product_id) AS product_key, *
FROM stg_products;

CREATE OR REPLACE TABLE dim_seller AS
SELECT row_number() OVER (ORDER BY seller_id) AS seller_key, *
FROM stg_sellers;

-- Order fulfilment: one row per order, with the delivery measures used everywhere.
CREATE OR REPLACE TABLE fact_order AS
SELECT
    row_number() OVER (ORDER BY o.order_id)                     AS order_key,
    o.order_id,
    o.customer_id,
    dc.customer_key,
    c.state                                                     AS customer_state,
    o.order_status,
    CAST(strftime(o.purchased_at, '%Y%m%d') AS INTEGER)         AS purchase_date_key,
    CAST(strftime(o.delivered_at, '%Y%m%d') AS INTEGER)         AS delivery_date_key,
    CAST(strftime(o.estimated_date, '%Y%m%d') AS INTEGER)       AS estimated_date_key,
    o.purchased_at,
    o.approved_at,
    o.carrier_at,
    o.delivered_at,
    o.estimated_date,
    o.order_status = 'delivered' AND o.delivered_at IS NOT NULL AS is_delivered,
    date_diff('day', CAST(o.purchased_at AS DATE), CAST(o.delivered_at AS DATE)) AS delivery_days,
    date_diff('day', CAST(o.purchased_at AS DATE), o.estimated_date)             AS promised_days,
    date_diff('day', o.estimated_date, CAST(o.delivered_at AS DATE))             AS days_vs_promise,
    CAST(o.delivered_at AS DATE) > o.estimated_date                              AS is_late,
    o.carrier_at < o.purchased_at                                                AS flag_carrier_before_purchase,
    o.delivered_at < o.carrier_at                                                AS flag_delivery_before_carrier
FROM stg_orders o
JOIN stg_customers c USING (customer_id)
JOIN dim_customer dc ON dc.customer_unique_id = c.customer_unique_id;

CREATE OR REPLACE TABLE fact_order_item AS
SELECT
    row_number() OVER (ORDER BY i.order_id, i.order_item_id) AS order_item_key,
    i.order_id,
    i.order_item_id,
    fo.order_key,
    dp.product_key,
    ds.seller_key,
    i.shipping_limit_at,
    i.price,
    i.freight_value,
    i.price + i.freight_value                                 AS line_value,
    fo.carrier_at > i.shipping_limit_at                        AS is_seller_handoff_late
FROM stg_order_items i
JOIN fact_order fo USING (order_id)
JOIN dim_product dp USING (product_id)
JOIN dim_seller ds USING (seller_id);

CREATE OR REPLACE TABLE fact_payment AS
SELECT
    row_number() OVER (ORDER BY p.order_id, p.payment_sequential) AS payment_key,
    p.order_id,
    fo.order_key,
    p.payment_sequential,
    p.payment_type,
    p.payment_installments,
    p.payment_value
FROM stg_payments p
JOIN fact_order fo USING (order_id);

CREATE OR REPLACE TABLE fact_review AS
SELECT
    row_number() OVER (ORDER BY r.review_id, r.order_id) AS review_key,
    r.review_id,
    r.order_id,
    fo.order_key,
    r.review_score,
    r.review_score >= 4                                   AS is_positive,
    r.review_score <= 2                                   AS is_negative,
    r.review_comment_message IS NOT NULL                  AS has_comment,
    r.review_created_at,
    r.review_answered_at
FROM stg_reviews r
JOIN fact_order fo USING (order_id);
