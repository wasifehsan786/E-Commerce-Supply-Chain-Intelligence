with products as (
    select * from {{ raw('olist_products_dataset') }}
),
translation as (
    select * from {{ raw('product_category_name_translation') }}
)
select
    p.product_id,
    coalesce(t.product_category_name_english, p.product_category_name, 'unknown') as category,
    cast(p.product_weight_g as double)        as weight_g,
    cast(p.product_length_cm as double)
      * cast(p.product_height_cm as double)
      * cast(p.product_width_cm as double)    as volume_cm3,
    cast(p.product_photos_qty as integer)     as photos
from products p
left join translation t using (product_category_name)
