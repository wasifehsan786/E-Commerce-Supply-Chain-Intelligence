select
    customer_state                          as state,
    count(*)                                as delivered_orders,
    avg(is_late::int)                       as late_rate,
    median(delivery_days)                   as median_delivery_days,
    avg(promised_days)                      as avg_promised_days,
    median(distance_km)                     as median_distance_km,
    sum(freight_value) / sum(product_value) as freight_share,
    avg(review_score)                       as avg_review
from {{ ref('delivery_orders') }}
group by 1
