select
    order_id,
    cast(payment_sequential as integer)       as payment_sequential,
    lower(trim(payment_type))                 as payment_type,
    cast(payment_installments as integer)     as installments,
    cast(payment_value as double)             as payment_value
from {{ raw('olist_order_payments_dataset') }}
