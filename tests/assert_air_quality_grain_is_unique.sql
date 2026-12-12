-- Fails if the staging model has more than one row per hour, station and pollutant.
select
    observed_at_utc,
    station_name,
    pollutant,
    count(*) as n
from {{ ref('stg_air_quality_hourly') }}
group by 1, 2, 3
having count(*) > 1
