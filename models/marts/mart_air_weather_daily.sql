-- One row per station and local (Europe/Zurich) calendar day.
-- Daily means are only reported when at least `min_hours` hourly values exist.

{% set min_hours = 18 %}

with hourly as (

    select * from {{ ref('mart_air_weather_hourly') }}

),

daily as (

    select
        observed_date_local,
        station_name,

        count(pm10_ugm3)  as pm10_hours,
        count(pm25_ugm3)  as pm25_hours,
        avg(pm10_ugm3)    as pm10_mean_ugm3,
        avg(pm25_ugm3)    as pm25_mean_ugm3,
        avg(no2_ugm3)     as no2_mean_ugm3,
        max(o3_ugm3)      as o3_max_hourly_ugm3,

        avg(temperature_c)           as temperature_mean_c,
        sum(precipitation_mm)        as precipitation_total_mm,
        avg(wind_speed_kmh)          as wind_speed_mean_kmh,
        avg(relative_humidity_pct)   as relative_humidity_mean_pct
    from hourly
    group by observed_date_local, station_name

)

select
    observed_date_local,
    station_name,
    case when pm10_hours >= {{ min_hours }} then pm10_mean_ugm3 end as pm10_mean_ugm3,
    case when pm25_hours >= {{ min_hours }} then pm25_mean_ugm3 end as pm25_mean_ugm3,
    no2_mean_ugm3,
    o3_max_hourly_ugm3,
    temperature_mean_c,
    precipitation_total_mm,
    wind_speed_mean_kmh,
    relative_humidity_mean_pct,
    -- WHO 2021 air quality guideline, 24-hour mean: PM10 45 µg/m3, PM2.5 15 µg/m3
    case when pm10_hours >= {{ min_hours }} then pm10_mean_ugm3 > 45 end as exceeds_who_pm10_24h,
    case when pm25_hours >= {{ min_hours }} then pm25_mean_ugm3 > 15 end as exceeds_who_pm25_24h
from daily
