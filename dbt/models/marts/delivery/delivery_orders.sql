-- Delivered orders in the analysis window with review and payment attached: the table behind the report,
-- the model and the Tableau dashboard.
select
    f.*,
    r.review_score,
    r.has_comment,
    p.payment_type,
    p.installments,
    case
        when f.distance_km is null then null
        when f.distance_km < 100 then '0-100 km'
        when f.distance_km < 500 then '100-500 km'
        when f.distance_km < 1000 then '500-1,000 km'
        when f.distance_km < 2000 then '1,000-2,000 km'
        else '2,000+ km'
    end as distance_band,
    case
        when not f.is_late then null
        when f.seller_shipped_late then 'Seller shipped late'
        else 'Carrier leg too slow'
    end as late_cause
from {{ ref('fct_orders') }} f
left join {{ ref('int_order_reviews') }} r using (order_id)
left join {{ ref('int_order_payments') }} p using (order_id)
where f.is_delivered
  and f.purchased_at >= timestamp '{{ var("window_start") }}'
  and f.purchased_at <  timestamp '{{ var("window_end") }}'
