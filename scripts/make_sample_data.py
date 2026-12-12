"""Create SYNTHETIC raw tables so the dbt project can be run without network access.

The values are random and have no meteorological or environmental meaning.
They only mimic the shape of the real raw tables created by scripts/ingest.py.
Never use this data for analysis.

Usage
    python scripts/make_sample_data.py
"""

from __future__ import annotations

import math
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

import duckdb

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "zurich.duckdb"
STATIONS = ["Stampfenbachstrasse", "Schimmelstrasse", "Rosengartenstrasse", "Heubeeribüel"]
POLLUTANTS = {"PM10": "µg/m3", "PM2.5": "µg/m3", "NO2": "µg/m3", "O3": "µg/m3"}
START = datetime(2024, 1, 1, tzinfo=timezone.utc)
DAYS = 30


def main() -> None:
    rnd = random.Random(42)
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(DB_PATH))
    con.execute("create schema if not exists raw")
    con.execute("drop table if exists raw.weather_hourly")
    con.execute("drop table if exists raw.air_quality_hourly")
    con.execute(
        """create table raw.weather_hourly (
            time varchar, temperature_2m double, precipitation double,
            wind_speed_10m double, relative_humidity_2m double, pressure_msl double)"""
    )
    con.execute(
        """create table raw.air_quality_hourly (
            Datum varchar, Standort varchar, Parameter varchar,
            Intervall varchar, Einheit varchar, Wert varchar, Status varchar)"""
    )

    weather, air = [], []
    for h in range(DAYS * 24):
        t = START + timedelta(hours=h)
        temp = 3 + 5 * math.sin(2 * math.pi * (t.hour - 9) / 24) + rnd.gauss(0, 1)
        weather.append(
            (
                t.strftime("%Y-%m-%dT%H:%M"),
                round(temp, 1),
                round(max(0.0, rnd.gauss(0.1, 0.4)), 1),
                round(abs(rnd.gauss(8, 4)), 1),
                round(min(100.0, max(20.0, rnd.gauss(80, 10))), 0),
                round(rnd.gauss(1015, 6), 1),
            )
        )
        local = t.astimezone(timezone(timedelta(hours=1)))
        stamp = local.strftime("%Y-%m-%dT%H:%M%z")
        for station in STATIONS:
            for pollutant, unit in POLLUTANTS.items():
                value = max(0.0, rnd.gauss(25, 12))
                # a few missing values and one negative sentinel-like value
                if rnd.random() < 0.03:
                    value_txt, status = "", "n"
                elif rnd.random() < 0.002:
                    value_txt, status = "-999", "n"
                else:
                    value_txt, status = f"{value:.1f}", "g"
                air.append((stamp, station, pollutant, "h1", unit, value_txt, status))

    con.executemany("insert into raw.weather_hourly values (?,?,?,?,?,?)", weather)
    con.executemany("insert into raw.air_quality_hourly values (?,?,?,?,?,?,?)", air)
    print(f"synthetic rows: weather={len(weather)}, air_quality={len(air)}")
    con.close()


if __name__ == "__main__":
    main()
