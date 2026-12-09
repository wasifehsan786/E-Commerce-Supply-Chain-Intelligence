select
    seller_id,
    cast(seller_zip_code_prefix as integer)   as zip_prefix,
    lower(trim(seller_city))                  as city,
    upper(trim(seller_state))                 as state
from {{ raw('olist_sellers_dataset') }}
