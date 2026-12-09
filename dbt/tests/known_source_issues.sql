{{ config(severity = 'warn') }}
-- Source issues documented in notebook 01 and kept as flags: this test warns (not fails) and lists them.
select order_id, 'carrier before purchase' as issue from {{ ref('fct_orders') }} where flag_carrier_before_purchase
union all
select order_id, 'delivery before carrier' from {{ ref('fct_orders') }} where flag_delivery_before_carrier
