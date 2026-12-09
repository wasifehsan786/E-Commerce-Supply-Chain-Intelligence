select
    count(*)                                                    as delivered_orders,
    avg(is_late::int)                                           as late_rate,
    median(delivery_days)                                       as median_delivery_days,
    avg(promised_days)                                          as avg_promised_days,
    avg((days_vs_promise <= -7)::int)                           as share_week_early,
    avg(review_score)                                           as avg_review,
    avg(review_score) filter (where is_late)                    as review_late,
    avg(review_score) filter (where not is_late)                as review_on_time,
    avg((review_score <= 2)::int) filter (where is_late)        as negative_share_late,
    avg((review_score <= 2)::int) filter (where not is_late)    as negative_share_on_time,
    sum(freight_value) / sum(product_value)                     as freight_share,
    avg((late_cause = 'Carrier leg too slow')::int) filter (where is_late) as carrier_share_of_late,
    median(distance_km)                                         as median_distance_km
from {{ ref('delivery_orders') }}
