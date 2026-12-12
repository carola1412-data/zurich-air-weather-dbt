select
    cast(time as timestamp)         as observed_at_utc,
    temperature_2m                  as temperature_c,
    precipitation                   as precipitation_mm,
    wind_speed_10m                  as wind_speed_kmh,
    relative_humidity_2m            as relative_humidity_pct,
    pressure_msl                    as pressure_hpa
from {{ source('raw', 'weather_hourly') }}
where time is not null
