select
    order_id,
    customer_id,
    lower(trim(order_status))                         as order_status,
    cast(order_purchase_timestamp as timestamp)       as purchased_at,
    cast(order_approved_at as timestamp)              as approved_at,
    cast(order_delivered_carrier_date as timestamp)   as carrier_at,
    cast(order_delivered_customer_date as timestamp)  as delivered_at,
    cast(order_estimated_delivery_date as date)       as estimated_date
from {{ raw('olist_orders_dataset') }}
