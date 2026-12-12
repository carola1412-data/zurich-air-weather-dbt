"""Load raw weather and air-quality data for Zurich into DuckDB.

Sources
- Weather: Open-Meteo Historical Weather API (https://open-meteo.com), hourly, UTC.
- Air quality: Stadt Zürich Open Data, hourly values per station (CC0).
  https://data.stadt-zuerich.ch/dataset/ugz_luftschadstoffmessung_stundenwerte

Usage
    python scripts/ingest.py --start 2024-01-01 --end 2024-12-31

Raw tables are dropped and recreated on every run (idempotent). All air-quality
columns are kept as text; typing happens in the dbt staging models.
"""

from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path

import duckdb
import requests

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "zurich.duckdb"
RAW_DIR = ROOT / "data" / "raw"

# Zurich city centre
LATITUDE = 47.3769
LONGITUDE = 8.5417

WEATHER_URL = "https://archive-api.open-meteo.com/v1/archive"
WEATHER_VARS = [
    "temperature_2m",
    "precipitation",
    "wind_speed_10m",
    "relative_humidity_2m",
    "pressure_msl",
]
AIR_URL = (
    "https://data.stadt-zuerich.ch/dataset/ugz_luftschadstoffmessung_stundenwerte"
    "/download/ugz_ogd_air_h1_{year}.csv"
)


def fetch_weather(start: date, end: date) -> dict:
    params = {
        "latitude": LATITUDE,
        "longitude": LONGITUDE,
        "start_date": start.isoformat(),
        "end_date": end.isoformat(),
        "hourly": ",".join(WEATHER_VARS),
        "timezone": "UTC",
    }
    resp = requests.get(WEATHER_URL, params=params, timeout=120)
    resp.raise_for_status()
    return resp.json()["hourly"]


def download_air_csv(year: int) -> Path:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    target = RAW_DIR / f"ugz_ogd_air_h1_{year}.csv"
    with requests.get(AIR_URL.format(year=year), stream=True, timeout=300) as resp:
        resp.raise_for_status()
        with open(target, "wb") as fh:
            for chunk in resp.iter_content(chunk_size=1 << 20):
                fh.write(chunk)
    return target


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--start", type=date.fromisoformat, required=True)
    parser.add_argument("--end", type=date.fromisoformat, required=True)
    args = parser.parse_args()
    if args.end < args.start:
        parser.error("--end must not be before --start")

    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(DB_PATH))
    con.execute("create schema if not exists raw")

    # --- weather -----------------------------------------------------------
    hourly = fetch_weather(args.start, args.end)
    con.execute("drop table if exists raw.weather_hourly")
    con.execute(
        """
        create table raw.weather_hourly (
            time varchar,
            temperature_2m double,
            precipitation double,
            wind_speed_10m double,
            relative_humidity_2m double,
            pressure_msl double
        )
        """
    )
    rows = list(zip(hourly["time"], *(hourly[v] for v in WEATHER_VARS)))
    con.executemany("insert into raw.weather_hourly values (?, ?, ?, ?, ?, ?)", rows)
    print(f"raw.weather_hourly: {len(rows)} rows")

    # --- air quality -------------------------------------------------------
    con.execute("drop table if exists raw.air_quality_hourly")
    first = True
    for year in range(args.start.year, args.end.year + 1):
        csv_path = download_air_csv(year)
        select = f"select * from read_csv('{csv_path}', all_varchar=true, header=true)"
        if first:
            con.execute(f"create table raw.air_quality_hourly as {select}")
            first = False
        else:
            con.execute(f"insert into raw.air_quality_hourly {select}")
    n = con.execute("select count(*) from raw.air_quality_hourly").fetchone()[0]
    cols = [r[0] for r in con.execute("describe raw.air_quality_hourly").fetchall()]
    print(f"raw.air_quality_hourly: {n} rows, columns: {cols}")
    con.close()


if __name__ == "__main__":
    main()
