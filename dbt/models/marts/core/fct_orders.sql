-- Order fulfilment, one row per order: the base for every delivery metric.
with o as (select * from {{ ref('stg_orders') }}),
c as (select * from {{ ref('stg_customers') }}),
i as (select * from {{ ref('int_order_items_summary') }}),
cz as (select * from {{ ref('int_zip_locations') }})
select
    o.order_id,
    c.customer_unique_id,
    c.state                                                       as customer_state,
    c.zip_prefix                                                  as customer_zip,
    i.main_seller_id                                              as seller_id,
    i.seller_state,
    i.category,
    o.order_status,
    o.purchased_at,
    o.approved_at,
    o.carrier_at,
    o.delivered_at,
    o.estimated_date,
    cast(o.purchased_at as date)                                  as purchase_date,
    cast(date_trunc('month', o.purchased_at) as date)             as purchase_month,
    o.order_status = 'delivered' and o.delivered_at is not null  as is_delivered,
    date_diff('day', cast(o.purchased_at as date), cast(o.delivered_at as date)) as delivery_days,
    date_diff('day', cast(o.purchased_at as date), o.estimated_date)             as promised_days,
    date_diff('day', o.estimated_date, cast(o.delivered_at as date))             as days_vs_promise,
    cast(o.delivered_at as date) > o.estimated_date                              as is_late,
    o.carrier_at > i.shipping_limit_at                                           as seller_shipped_late,
    date_diff('hour', o.purchased_at, o.carrier_at) / 24.0                       as days_to_carrier,
    i.items,
    i.sellers,
    i.product_value,
    i.freight_value,
    i.weight_g,
    i.volume_cm3,
    {{ haversine_km('cz.latitude', 'cz.longitude', 'sz.latitude', 'sz.longitude') }} as distance_km,
    cz.latitude                                                   as customer_lat,
    cz.longitude                                                  as customer_lng,
    sz.latitude                                                   as seller_lat,
    sz.longitude                                                  as seller_lng,
    c.state = i.seller_state                                      as same_state,
    o.carrier_at < o.purchased_at                                 as flag_carrier_before_purchase,
    o.delivered_at < o.carrier_at                                 as flag_delivery_before_carrier
from o
join c using (customer_id)
left join i using (order_id)
left join cz on cz.zip_prefix = c.zip_prefix
left join {{ ref('int_zip_locations') }} sz on sz.zip_prefix = i.seller_zip
