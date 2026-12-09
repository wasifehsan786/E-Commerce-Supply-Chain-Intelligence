select
    cast(strftime(d, '%Y%m%d') as integer) as date_key,
    cast(d as date)                        as date,
    year(d)                                as year,
    quarter(d)                             as quarter,
    month(d)                               as month,
    strftime(d, '%b')                      as month_name,
    cast(date_trunc('month', d) as date)   as month_start,
    dayofweek(d) in (0, 6)                 as is_weekend
from range(date '2016-09-01', date '2018-12-31', interval 1 day) t(d)
