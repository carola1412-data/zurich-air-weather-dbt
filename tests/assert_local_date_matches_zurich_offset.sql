-- Zurich is UTC+1 (winter) or UTC+2 (summer), so the local date equals the UTC date for
-- UTC hours 00-20, and is the next day for UTC hour 23 (22 and 21 depend on the season).
-- Fails if the local date is shifted the wrong way (e.g. depends on the machine's time zone).
select
    observed_at_utc,
    observed_date_local
from {{ ref('mart_air_weather_hourly') }}
where (
        extract(hour from observed_at_utc) <= 20
        and observed_date_local <> cast(observed_at_utc as date)
    )
    or (
        extract(hour from observed_at_utc) = 23
        and observed_date_local <> cast(observed_at_utc as date) + 1
    )
