-- One point per ZIP prefix: median coordinates, most common city and state (design from notebook 03).
select
    zip_prefix,
    median(latitude)  as latitude,
    median(longitude) as longitude,
    mode(city)        as city,
    mode(state)       as state
from {{ ref('stg_geolocation') }}
group by zip_prefix
