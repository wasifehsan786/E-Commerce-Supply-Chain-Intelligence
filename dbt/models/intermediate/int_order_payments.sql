select
    order_id,
    arg_max(payment_type, payment_value)       as payment_type,
    max(installments)                          as installments,
    sum(payment_value)                         as payment_value
from {{ ref('stg_payments') }}
group by order_id
