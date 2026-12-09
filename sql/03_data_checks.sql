-- 03 Data checks: one row per check. passed = true means the rule holds.
-- Flags (passed = false with severity 'flag') are known source issues that are kept, not fixed.

CREATE OR REPLACE TABLE data_checks AS
SELECT * FROM (
    SELECT 'fact_order one row per order' AS check_name, 'error' AS severity,
           count(*) = count(DISTINCT order_id) AS passed, count(*) - count(DISTINCT order_id) AS affected
    FROM fact_order
    UNION ALL
    SELECT 'every order has a customer', 'error', count(*) FILTER (WHERE customer_key IS NULL) = 0,
           count(*) FILTER (WHERE customer_key IS NULL)
    FROM fact_order
    UNION ALL
    SELECT 'order rows match raw file', 'error',
           (SELECT count(*) FROM fact_order) = (SELECT count(*) FROM stg_orders),
           abs((SELECT count(*) FROM fact_order) - (SELECT count(*) FROM stg_orders))
    UNION ALL
    SELECT 'order items unique on order_id + item', 'error',
           count(*) = count(DISTINCT (order_id, order_item_id)), count(*) - count(DISTINCT (order_id, order_item_id))
    FROM fact_order_item
    UNION ALL
    SELECT 'order item rows match raw file', 'error',
           (SELECT count(*) FROM fact_order_item) = (SELECT count(*) FROM stg_order_items),
           abs((SELECT count(*) FROM fact_order_item) - (SELECT count(*) FROM stg_order_items))
    UNION ALL
    SELECT 'payments unique on order_id + sequence', 'error',
           count(*) = count(DISTINCT (order_id, payment_sequential)), count(*) - count(DISTINCT (order_id, payment_sequential))
    FROM fact_payment
    UNION ALL
    SELECT 'reviews unique on review_id + order_id', 'error',
           count(*) = count(DISTINCT (review_id, order_id)), count(*) - count(DISTINCT (review_id, order_id))
    FROM fact_review
    UNION ALL
    SELECT 'review scores between 1 and 5', 'error',
           count(*) FILTER (WHERE review_score NOT BETWEEN 1 AND 5) = 0, count(*) FILTER (WHERE review_score NOT BETWEEN 1 AND 5)
    FROM fact_review
    UNION ALL
    SELECT 'no negative prices or freight', 'error',
           count(*) FILTER (WHERE price < 0 OR freight_value < 0) = 0, count(*) FILTER (WHERE price < 0 OR freight_value < 0)
    FROM fact_order_item
    UNION ALL
    SELECT 'delivered orders have a delivery date', 'flag',
           count(*) FILTER (WHERE order_status = 'delivered' AND delivered_at IS NULL) = 0,
           count(*) FILTER (WHERE order_status = 'delivered' AND delivered_at IS NULL)
    FROM fact_order
    UNION ALL
    SELECT 'carrier handoff not before purchase', 'flag',
           count(*) FILTER (WHERE flag_carrier_before_purchase) = 0, count(*) FILTER (WHERE flag_carrier_before_purchase)
    FROM fact_order
    UNION ALL
    SELECT 'delivery not before carrier handoff', 'flag',
           count(*) FILTER (WHERE flag_delivery_before_carrier) = 0, count(*) FILTER (WHERE flag_delivery_before_carrier)
    FROM fact_order
    UNION ALL
    SELECT 'every order has at least one item', 'flag',
           count(*) FILTER (WHERE order_id NOT IN (SELECT order_id FROM fact_order_item)) = 0,
           count(*) FILTER (WHERE order_id NOT IN (SELECT order_id FROM fact_order_item))
    FROM fact_order
    UNION ALL
    SELECT 'payments equal items + freight (within 1 BRL)', 'flag', count(*) = 0, count(*)
    FROM (
        SELECT i.order_id
        FROM (SELECT order_id, sum(line_value) v FROM fact_order_item GROUP BY 1) i
        JOIN (SELECT order_id, sum(payment_value) v FROM fact_payment GROUP BY 1) p USING (order_id)
        WHERE abs(i.v - p.v) > 1
    )
);
