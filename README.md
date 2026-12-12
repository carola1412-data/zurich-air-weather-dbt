# zurich-air-weather-dbt

A dbt project that joins hourly weather and air-quality open data for Zurich. It uses DuckDB, so it runs locally without a server, and it comes with tests and auto-generated documentation.

## Data sources

| Data | Source | License |
|---|---|---|
| Hourly weather (temperature, precipitation, wind, humidity, pressure) | [Open-Meteo Historical Weather API](https://open-meteo.com/en/docs/historical-weather-api) | See Open-Meteo terms; cite Zippenfenig (2023), doi:10.5281/zenodo.7970649. Based on Copernicus ERA5 reanalysis. |
| Hourly air quality (PM10, PM2.5, NO2, O3, ...) per station | [Stadt Zürich Open Data](https://data.stadt-zuerich.ch/dataset/ugz_luftschadstoffmessung_stundenwerte) | CC0 |

## Lineage

```
raw.weather_hourly ─────► stg_weather_hourly ──────┐
                                                    ├─► mart_air_weather_hourly ─► mart_air_weather_daily
raw.air_quality_hourly ─► stg_air_quality_hourly ──┘
```

- **staging**: types, renames, converts timestamps to UTC, drops missing and negative measurements.
- **mart_air_weather_hourly**: one row per station and hour, pollutants as columns, joined to the weather.
- **mart_air_weather_daily**: one row per station and local day (Europe/Zurich). PM daily means need at least 18 hourly values. Includes flags for the WHO 2021 24-hour guidelines (PM10 45 µg/m³, PM2.5 15 µg/m³).

## Quick start

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Option A: real data (needs internet access)
python scripts/ingest.py --start 2024-01-01 --end 2024-12-31

# Option B: synthetic data, only to try the project offline (not for analysis)
python scripts/make_sample_data.py

dbt build --profiles-dir .
dbt docs generate --profiles-dir . && dbt docs serve --profiles-dir .
```

## Tests

Schema tests (`not_null`, `unique`) on keys, plus singular tests in `tests/` for the grain of the staging and daily models and for plausible value ranges.

## Known limitations

- The staging model for air quality assumes the CSV columns `Datum`, `Standort`, `Parameter`, `Intervall`, `Einheit`, `Wert`, `Status`. This could not be checked against the live CSV when the project was written. After the first real load, `scripts/ingest.py` prints the actual column names: compare them and adjust `models/staging/stg_air_quality_hourly.sql` if they differ.
- The weather is one point for the city centre (47.3769, 8.5417), not per station.
- Only PM10, PM2.5, NO2 and O3 are pivoted in the marts.
