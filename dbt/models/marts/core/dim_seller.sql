select s.seller_id, s.city, s.state, s.zip_prefix, z.latitude, z.longitude
from {{ ref('stg_sellers') }} s
left join {{ ref('int_zip_locations') }} z using (zip_prefix)
