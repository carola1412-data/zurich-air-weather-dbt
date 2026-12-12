"""Export mart_air_weather_daily to docs/data/daily.json for the static dashboard.

Usage
    python scripts/export_dashboard_data.py
    python scripts/export_dashboard_data.py --db data/zurich.duckdb --out docs/data/daily.json

Run it after `dbt build`. The output is a small JSON file (one record per station and
day) that docs/index.html reads in the browser, so GitHub Pages needs no backend.
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent

QUERY = """
select
    cast(observed_date_local as varchar)  as d,
    station_name                          as s,
    pm10_mean_ugm3                        as pm10,
    pm25_mean_ugm3                        as pm25,
    no2_mean_ugm3                         as no2,
    o3_max_hourly_ugm3                    as o3max,
    temperature_mean_c                    as t,
    precipitation_total_mm                as p,
    wind_speed_mean_kmh                   as w,
    relative_humidity_mean_pct            as h,
    exceeds_who_pm10_24h                  as x10,
    exceeds_who_pm25_24h                  as x25
from main.mart_air_weather_daily
order by station_name, observed_date_local
"""


def clean(value):
    if isinstance(value, float):
        return round(value, 1)
    return value


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--db", type=Path, default=ROOT / "data" / "zurich.duckdb")
    parser.add_argument("--out", type=Path, default=ROOT / "docs" / "data" / "daily.json")
    args = parser.parse_args()

    con = duckdb.connect(str(args.db), read_only=True)
    cursor = con.execute(QUERY)
    columns = [c[0] for c in cursor.description]
    rows = [dict(zip(columns, map(clean, r))) for r in cursor.fetchall()]
    con.close()
    if not rows:
        raise SystemExit("mart_air_weather_daily is empty: run `dbt build` first")

    payload = {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
        "stations": sorted({r["s"] for r in rows}),
        "date_min": min(r["d"] for r in rows),
        "date_max": max(r["d"] for r in rows),
        "rows": rows,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"wrote {args.out} ({len(rows)} rows, {payload['date_min']} .. {payload['date_max']})")


if __name__ == "__main__":
    main()
