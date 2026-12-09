select
    case
        when days_vs_promise <= -15 then 1 when days_vs_promise <= -8 then 2
        when days_vs_promise <= -1 then 3 when days_vs_promise = 0 then 4
        when days_vs_promise <= 3 then 5 when days_vs_promise <= 7 then 6
        when days_vs_promise <= 14 then 7 else 8
    end                                         as band_order,
    case
        when days_vs_promise <= -15 then '15+ days early' when days_vs_promise <= -8 then '8-14 days early'
        when days_vs_promise <= -1 then '1-7 days early' when days_vs_promise = 0 then 'On the day'
        when days_vs_promise <= 3 then '1-3 days late' when days_vs_promise <= 7 then '4-7 days late'
        when days_vs_promise <= 14 then '8-14 days late' else '15+ days late'
    end                                         as delay_band,
    count(*)                                    as orders,
    avg(review_score)                           as avg_review,
    avg((review_score <= 2)::int)               as negative_share
from {{ ref('delivery_orders') }}
where review_score is not null
group by 1, 2
