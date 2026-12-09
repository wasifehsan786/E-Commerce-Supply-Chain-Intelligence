select
    purchase_month,
    count(*)                       as delivered_orders,
    avg(is_late::int)              as late_rate,
    median(delivery_days)          as median_delivery_days,
    avg(promised_days)             as avg_promised_days,
    avg(review_score)              as avg_review
from {{ ref('delivery_orders') }}
group by 1
