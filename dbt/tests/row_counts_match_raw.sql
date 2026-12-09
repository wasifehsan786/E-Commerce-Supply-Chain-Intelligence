-- No order or item may be lost or duplicated between the raw files and the facts.
select 'orders' as tbl from (select count(*) n from {{ ref('fct_orders') }}) where n <> 99441
union all
select 'order items' from (select count(*) n from {{ ref('fct_order_items') }}) where n <> 112650
