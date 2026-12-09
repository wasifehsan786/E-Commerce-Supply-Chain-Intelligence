-- One row per person (customer_unique_id), located at their most recent order.
with ranked as (
    select c.*, o.purchased_at,
           row_number() over (partition by c.customer_unique_id order by o.purchased_at desc) as rn
    from {{ ref('stg_customers') }} c
    join {{ ref('stg_orders') }} o using (customer_id)
)
select
    customer_unique_id,
    city,
    state,
    zip_prefix
from ranked
where rn = 1
