select
    i.order_id, i.order_item_id, i.product_id, i.seller_id,
    i.shipping_limit_at, i.price, i.freight_value,
    i.price + i.freight_value as line_value
from {{ ref('stg_order_items') }} i
