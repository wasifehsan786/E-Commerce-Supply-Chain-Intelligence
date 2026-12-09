-- Order items rolled up to one row per order, so they can be joined to orders without fan-out.
with items as (
    select i.*, p.category, p.weight_g, p.volume_cm3, s.state as seller_state, s.zip_prefix as seller_zip
    from {{ ref('stg_order_items') }} i
    left join {{ ref('stg_products') }} p using (product_id)
    left join {{ ref('stg_sellers') }} s using (seller_id)
)
select
    order_id,
    count(*)                                   as items,
    count(distinct seller_id)                  as sellers,
    sum(price)                                 as product_value,
    sum(freight_value)                         as freight_value,
    sum(weight_g)                              as weight_g,
    sum(volume_cm3)                            as volume_cm3,
    min(shipping_limit_at)                     as shipping_limit_at,
    arg_max(seller_id, price)                  as main_seller_id,
    arg_max(seller_state, price)               as seller_state,
    arg_max(seller_zip, price)                 as seller_zip,
    arg_max(category, price)                   as category
from items
group by order_id
