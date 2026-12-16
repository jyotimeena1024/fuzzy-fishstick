"""Download every 311 request created in 2023 from NYC Open Data (erm2-nwe9), one parquet file per month.

Run:  python -m project_b.download        (about 3.2M rows; resumes if interrupted)
"""
import io
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd
import requests

from project_b.schema import COLUMNS

URL = "https://data.cityofnewyork.us/resource/erm2-nwe9.csv"
HERE = Path(__file__).parent / "data"
RAW, FULL = HERE / "raw", HERE / "full"


def fetch_day(day: pd.Timestamp) -> Path:
    out = RAW / f"{day:%Y-%m-%d}.parquet"
    if out.exists():
        return out
    nxt = day + pd.Timedelta(days=1)
    params = {
        "$select": ",".join(COLUMNS),
        "$where": f"created_date >= '{day:%Y-%m-%d}T00:00:00' AND created_date < '{nxt:%Y-%m-%d}T00:00:00'",
        "$order": "unique_key",
        "$limit": 50000,
    }
    for attempt in range(6):
        try:
            r = requests.get(URL, params=params, timeout=180)
            r.raise_for_status()
            df = pd.read_csv(io.StringIO(r.content.decode("utf-8")), dtype=str, keep_default_na=False, na_values=[""])
            if len(df) == 50000:
                raise RuntimeError(f"{day:%Y-%m-%d} hit the page limit; rows would be lost")
            tmp = out.with_suffix(".tmp")
            df.to_parquet(tmp, compression="zstd", index=False)
            tmp.replace(out)
            return out
        except requests.RequestException:
            if attempt == 5:
                raise
            time.sleep(5 * 2**attempt)


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    FULL.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(6) as pool:
        files = list(pool.map(fetch_day, pd.date_range("2023-01-01", "2023-12-31")))
    for month in range(1, 13):
        parts = [pd.read_parquet(f) for f in files if f.name.startswith(f"2023-{month:02d}")]
        pd.concat(parts).to_parquet(FULL / f"2023-{month:02d}.parquet", compression="zstd", compression_level=19, index=False)
    print("rows:", sum(len(pd.read_parquet(f, columns=["unique_key"])) for f in FULL.glob("*.parquet")))


if __name__ == "__main__":
    main()
