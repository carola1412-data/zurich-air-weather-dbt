-- Fails on duplicate station/day rows or physically implausible daily values.
select 'duplicate_grain' as problem, station_name, observed_date_local
from {{ ref('mart_air_weather_daily') }}
group by station_name, observed_date_local
having count(*) > 1

union all

select 'implausible_value', station_name, observed_date_local
from {{ ref('mart_air_weather_daily') }}
where temperature_mean_c not between -40 and 45
   or precipitation_total_mm < 0
   or pm10_mean_ugm3 < 0
   or pm25_mean_ugm3 < 0
