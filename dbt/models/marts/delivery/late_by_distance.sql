select
    distance_band,
    min(distance_km)               as min_km,
    count(*)                       as delivered_orders,
    avg(is_late::int)              as late_rate,
    median(delivery_days)          as median_delivery_days,
    avg(promised_days)             as avg_promised_days,
    sum(freight_value) / sum(product_value) as freight_share
from {{ ref('delivery_orders') }}
where distance_band is not null
group by 1
