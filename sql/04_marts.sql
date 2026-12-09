-- 04 Analysis marts used by the notebook, the Streamlit app and Power BI.
-- Analysis window: orders purchased 2017-01-01 to 2018-08-31 (the months outside it hold only a handful of orders).

CREATE OR REPLACE MACRO in_window(ts) AS ts >= TIMESTAMP '2017-01-01' AND ts < TIMESTAMP '2018-09-01';

-- One row per order: the base for every chart, with item, review and payment facts aggregated first (no fan-out).
CREATE OR REPLACE TABLE mart_orders AS
WITH items AS (
    SELECT
        i.order_id,
        count(*)                                   AS items,
        CAST(sum(i.price) AS DOUBLE)               AS product_value,
        CAST(sum(i.freight_value) AS DOUBLE)       AS freight_value,
        bool_or(i.is_seller_handoff_late)          AS seller_handoff_late,
        arg_max(p.category, i.price)               AS main_category,
        arg_max(s.seller_id, i.price)              AS main_seller_id,
        arg_max(s.state, i.price)                  AS seller_state,
        count(DISTINCT i.seller_key)               AS sellers
    FROM fact_order_item i
    JOIN dim_product p USING (product_key)
    JOIN dim_seller s USING (seller_key)
    GROUP BY 1
),
reviews AS (
    SELECT order_id, avg(review_score) AS review_score
    FROM fact_review GROUP BY 1
),
payments AS (
    SELECT order_id,
           arg_max(payment_type, payment_value) AS payment_type,
           max(payment_installments)            AS installments,
           CAST(sum(payment_value) AS DOUBLE)   AS payment_value
    FROM fact_payment GROUP BY 1
)
SELECT
    o.order_id,
    CAST(o.purchased_at AS DATE)                         AS purchase_date,
    CAST(date_trunc('month', o.purchased_at) AS DATE)    AS purchase_month,
    o.customer_key,
    o.customer_state,
    i.seller_state,
    i.main_seller_id                                     AS seller_id,
    i.main_category                                      AS category,
    i.items,
    i.sellers,
    i.product_value,
    i.freight_value,
    o.order_status,
    o.is_delivered,
    o.delivery_days,
    o.promised_days,
    o.days_vs_promise,
    o.is_late,
    i.seller_handoff_late,
    r.review_score,
    p.payment_type,
    p.installments,
    p.payment_value
FROM fact_order o
JOIN items i USING (order_id)
LEFT JOIN reviews r USING (order_id)
LEFT JOIN payments p USING (order_id)
WHERE in_window(o.purchased_at);

-- Delivered orders only, for delivery metrics.
CREATE OR REPLACE VIEW delivered AS
SELECT * FROM mart_orders WHERE is_delivered AND delivery_days IS NOT NULL;

CREATE OR REPLACE TABLE mart_kpis AS
SELECT
    (SELECT count(*) FROM mart_orders)                                    AS orders,
    (SELECT sum(product_value) FROM mart_orders)                          AS product_sales,
    (SELECT sum(freight_value) FROM mart_orders)                          AS freight,
    (SELECT sum(freight_value) / sum(product_value) FROM mart_orders)     AS freight_share,
    count(*)                                                               AS delivered_orders,
    avg(is_late::INT)                                                      AS late_rate,
    median(delivery_days)                                                  AS median_delivery_days,
    avg(promised_days)                                                     AS avg_promised_days,
    avg(review_score)                                                      AS avg_review,
    avg(review_score) FILTER (WHERE is_late)                               AS review_late,
    avg(review_score) FILTER (WHERE NOT is_late)                           AS review_on_time,
    avg((review_score <= 2)::INT) FILTER (WHERE is_late)                   AS negative_share_late,
    avg((review_score <= 2)::INT) FILTER (WHERE NOT is_late)               AS negative_share_on_time
FROM delivered;

CREATE OR REPLACE TABLE mart_monthly AS
SELECT
    m.purchase_month,
    count(*)                                         AS orders,
    sum(product_value)                               AS product_sales,
    sum(freight_value)                               AS freight,
    avg(is_late::INT) FILTER (WHERE is_delivered)    AS late_rate,
    median(delivery_days) FILTER (WHERE is_delivered) AS median_delivery_days,
    avg(review_score)                                AS avg_review
FROM mart_orders m
GROUP BY 1 ORDER BY 1;

CREATE OR REPLACE TABLE mart_state AS
WITH centre AS (
    SELECT state, median(latitude) AS latitude, median(longitude) AS longitude
    FROM dim_geography GROUP BY 1
)
SELECT
    customer_state                                   AS state,
    any_value(c.latitude)                            AS latitude,
    any_value(c.longitude)                           AS longitude,
    count(*)                                         AS delivered_orders,
    avg(is_late::INT)                                AS late_rate,
    median(delivery_days)                            AS median_delivery_days,
    avg(promised_days)                               AS avg_promised_days,
    sum(freight_value) / sum(product_value)          AS freight_share,
    avg(freight_value)                               AS avg_freight,
    avg(review_score)                                AS avg_review
FROM delivered d
LEFT JOIN centre c ON c.state = d.customer_state
GROUP BY 1 ORDER BY late_rate DESC;

-- How review scores change with days early (negative) or late (positive) against the promised date.
CREATE OR REPLACE TABLE mart_delay_reviews AS
SELECT
    CASE
        WHEN days_vs_promise <= -15 THEN '15+ days early'
        WHEN days_vs_promise <= -8  THEN '8-14 days early'
        WHEN days_vs_promise <= -1  THEN '1-7 days early'
        WHEN days_vs_promise = 0    THEN 'On the day'
        WHEN days_vs_promise <= 3   THEN '1-3 days late'
        WHEN days_vs_promise <= 7   THEN '4-7 days late'
        WHEN days_vs_promise <= 14  THEN '8-14 days late'
        ELSE '15+ days late'
    END AS delay_band,
    CASE
        WHEN days_vs_promise <= -15 THEN 1 WHEN days_vs_promise <= -8 THEN 2
        WHEN days_vs_promise <= -1 THEN 3 WHEN days_vs_promise = 0 THEN 4
        WHEN days_vs_promise <= 3 THEN 5 WHEN days_vs_promise <= 7 THEN 6
        WHEN days_vs_promise <= 14 THEN 7 ELSE 8
    END AS band_order,
    count(*)                                         AS orders,
    avg(review_score)                                AS avg_review,
    avg((review_score <= 2)::INT)                    AS negative_share
FROM delivered
WHERE review_score IS NOT NULL
GROUP BY 1, 2 ORDER BY 2;

-- Why was it late? Seller handed to the carrier after the shipping limit, or the carrier leg ran over.
CREATE OR REPLACE TABLE mart_late_cause AS
SELECT
    CASE WHEN seller_handoff_late THEN 'Seller shipped late' ELSE 'Carrier leg too slow' END AS cause,
    count(*)                                         AS late_orders,
    count(*) / sum(count(*)) OVER ()                 AS share
FROM delivered
WHERE is_late
GROUP BY 1;

CREATE OR REPLACE TABLE mart_sellers AS
SELECT
    m.seller_id,
    s.state                                          AS seller_state,
    s.city                                           AS seller_city,
    count(*)                                         AS delivered_orders,
    sum(product_value)                               AS product_sales,
    avg(is_late::INT)                                AS late_rate,
    avg(seller_handoff_late::INT)                    AS handoff_late_rate,
    median(delivery_days)                            AS median_delivery_days,
    avg(review_score)                                AS avg_review
FROM delivered m
JOIN dim_seller s USING (seller_id)
GROUP BY 1, 2, 3;

CREATE OR REPLACE TABLE mart_categories AS
SELECT
    category,
    count(*)                                         AS orders,
    sum(product_value)                               AS product_sales,
    sum(freight_value) / sum(product_value)          AS freight_share,
    avg(is_late::INT) FILTER (WHERE is_delivered)    AS late_rate,
    avg(review_score)                                AS avg_review
FROM mart_orders
GROUP BY 1 ORDER BY product_sales DESC;

CREATE OR REPLACE TABLE mart_payments AS
SELECT
    payment_type,
    count(*)                                         AS orders,
    sum(payment_value)                               AS payment_value,
    avg(installments)                                AS avg_installments
FROM mart_orders
WHERE payment_type IS NOT NULL
GROUP BY 1 ORDER BY orders DESC;
