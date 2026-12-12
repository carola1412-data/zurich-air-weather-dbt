-- One row per station and hour: main pollutants pivoted to columns, joined to the weather of that hour.

with air as (

    select
        observed_at_utc,
        station_name,
        max(case when pollutant = 'PM10'  then value end) as pm10_ugm3,
        max(case when pollutant = 'PM2.5' then value end) as pm25_ugm3,
        max(case when pollutant = 'NO2'   then value end) as no2_ugm3,
        max(case when pollutant = 'O3'    then value end) as o3_ugm3
    from {{ ref('stg_air_quality_hourly') }}
    group by observed_at_utc, station_name

),

weather as (

    select * from {{ ref('stg_weather_hourly') }}

)

select
    air.observed_at_utc,
    -- observed_at_utc is a naive UTC timestamp: first mark it as UTC, then convert to Zurich time.
    -- (Passing the naive value straight to timezone('Europe/Zurich', ...) would read it as local
    -- time and make the result depend on the session time zone of the machine running dbt.)
    cast(timezone('Europe/Zurich', timezone('UTC', air.observed_at_utc)) as date) as observed_date_local,
    air.station_name,
    air.pm10_ugm3,
    air.pm25_ugm3,
    air.no2_ugm3,
    air.o3_ugm3,
    weather.temperature_c,
    weather.precipitation_mm,
    weather.wind_speed_kmh,
    weather.relative_humidity_pct,
    weather.pressure_hpa
from air
left join weather
    on air.observed_at_utc = weather.observed_at_utc
