select
    cast(geolocation_zip_code_prefix as integer) as zip_prefix,
    cast(geolocation_lat as double)              as latitude,
    cast(geolocation_lng as double)              as longitude,
    lower(trim(geolocation_city))                as city,
    upper(trim(geolocation_state))               as state
from {{ raw('olist_geolocation_dataset') }}
-- a few points fall outside Brazil's bounding box; drop them so distances stay meaningful
where cast(geolocation_lat as double) between -34 and 6
  and cast(geolocation_lng as double) between -74 and -34
