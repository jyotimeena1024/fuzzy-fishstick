"""Loading, the reference/test split, and clean test batches."""
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

FULL = Path(__file__).parent / "data" / "full"
BATCH_ROWS = 5_000
N_BATCHES = 20

# Closed requests whose own text says the complaint is open. Real defects found by profile.py; removed
# from "clean" batches so that finding them is not counted as a false alarm.
STILL_OPEN = r"complaint is still open|conditions are still open"
OPEN_STATES = ["Open", "In Progress", "Pending", "Assigned", "Started"]
DONE_TEXTS = r"repaired the problem\.$|collected the requested items\.$"


def typed(df: pd.DataFrame) -> pd.DataFrame:
    """What a healthy feed delivers: numbers as numbers, everything else as text."""
    df = df.copy()
    df["unique_key"] = df["unique_key"].astype("int64")
    for c in ("latitude", "longitude"):
        df[c] = df[c].astype("float64")
    return df


@lru_cache
def load(first_month: int = 1, last_month: int = 12) -> pd.DataFrame:
    files = [FULL / f"2023-{m:02d}.parquet" for m in range(first_month, last_month + 1)]
    if not all(f.exists() for f in files):
        raise FileNotFoundError("2023 data is missing; run: python -m project_b.download")
    return typed(pd.concat([pd.read_parquet(f) for f in files], ignore_index=True))


def reference() -> pd.DataFrame:
    """January to June: what detectors may learn from, real defects included."""
    return load(1, 6)


def known_defects(df: pd.DataFrame) -> pd.Series:
    """Rows with a defect documented in the raw-data profile."""
    created, closed = (pd.to_datetime(df[c], errors="coerce") for c in ("created_date", "closed_date"))
    text = df["resolution_description"].fillna("")
    return (
        (closed < created)
        | df.duplicated([c for c in df.columns if c != "unique_key"], keep=False)
        | (df["status"].eq("Closed") & text.str.contains(STILL_OPEN))
        | (df["status"].isin(OPEN_STATES) & text.str.contains(DONE_TEXTS))
        | df["incident_zip"].eq("12345")
    )


@lru_cache
def clean_batches() -> tuple[pd.DataFrame, ...]:
    """20 batches of 5,000 consecutive requests from July to December, with documented defects removed."""
    df = load(7, 12).sort_values(["created_date", "unique_key"], ignore_index=True)
    rng = np.random.default_rng(311)
    starts = rng.choice(len(df) // (BATCH_ROWS * 2), N_BATCHES, replace=False) * BATCH_ROWS * 2
    out = []
    for s in sorted(starts):
        b = df.iloc[s:s + BATCH_ROWS * 2]
        out.append(b[~known_defects(b)].head(BATCH_ROWS).reset_index(drop=True))
    return tuple(out)
