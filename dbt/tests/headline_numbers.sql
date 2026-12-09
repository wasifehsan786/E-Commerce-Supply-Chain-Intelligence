-- Locks the numbers quoted in the README and the report; fails if the data or logic drifts.
select * from {{ ref('delivery_kpis') }}
where delivered_orders <> 96203
   or abs(late_rate - 0.0679) > 0.0005
   or median_delivery_days <> 10
   or abs(review_late - 2.27) > 0.01
   or abs(review_on_time - 4.29) > 0.01
   or abs(carrier_share_of_late - 0.723) > 0.002
