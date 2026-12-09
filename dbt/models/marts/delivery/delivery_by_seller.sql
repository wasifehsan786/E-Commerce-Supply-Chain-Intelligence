with s as (
    select
        seller_id,
        any_value(seller_state)                as seller_state,
        count(*)                               as delivered_orders,
        avg(is_late::int)                      as late_rate,
        avg(seller_shipped_late::int)          as shipped_late_rate,
        median(days_to_carrier)                as median_days_to_carrier,
        avg(review_score)                      as avg_review,
        sum(product_value)                     as product_sales
    from {{ ref('delivery_orders') }}
    group by 1
)
select
    s.*,
    s.delivered_orders >= {{ var('late_seller_min_orders') }}
      and s.late_rate >= 2 * k.late_rate      as on_watch_list
from s cross join {{ ref('delivery_kpis') }} k
