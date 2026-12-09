-- The distance finding: the farthest band must be late more often than the nearest.
select * from (
    select
        max(late_rate) filter (where distance_band = '2,000+ km') as far,
        max(late_rate) filter (where distance_band = '0-100 km')  as near
    from {{ ref('late_by_distance') }}
) where far <= near
