with source as (

    select * from {{ source('raw', 'air_quality_hourly') }}

),

typed as (

    select
        -- Datum carries a UTC offset (e.g. 2024-01-01T01:00+0100); normalise to UTC.
        timezone('UTC', try_cast(Datum as timestamptz))  as observed_at_utc,
        trim(Standort)                                   as station_name,
        upper(trim(Parameter))                           as pollutant,
        Einheit                                          as unit,
        try_cast(Wert as double)                         as value,
        Status                                           as status
    from source

)

select *
from typed
where observed_at_utc is not null
  and value is not null
  -- concentrations cannot be negative; drops sentinel values such as -999
  and value >= 0
