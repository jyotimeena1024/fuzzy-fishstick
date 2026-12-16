"""Corruption injector: 12 problem types at a controlled rate.

    inject(batch, "lat_lon_swapped", rate=0.01, rng=np.random.default_rng(1)) -> (bad_batch, truth)

truth["rows"] = positions of corrupted rows (row-level problems)
truth["column"], truth["agency"] = what was damaged (batch-level problems)
"""
import numpy as np
import pandas as pd

TEXT = "resolution_description"

# Wording that does not occur anywhere in the 2023 data, to test more than memorised templates.
NOVEL_OPEN = ["We have not been able to look at this yet and it stays on our list.", "A crew has yet to visit; we expect to get there next month.",
              "Work has not started on this request.", "This is waiting for parts and nothing has been done so far.",
              "Our team is still working on the repair.", "An inspector has not been assigned to your case."]
NOVEL_DONE = ["The pothole was filled last Tuesday and no further work is needed.", "Crew finished the job and left the site clean.",
              "We took care of this and consider the matter settled.", "The broken lamp now works again; nothing remains to be done.",
              "This was dealt with on the first visit.", "The problem no longer exists after our visit."]
FIRST = ["Maria", "James", "Wei", "Aisha", "Carlos", "Priya", "Olga", "Kwame", "Fatima", "Daniel"]
LAST = ["Lopez", "Okafor", "Zhang", "Rahman", "Novak", "Iyer", "Petrova", "Mensah", "Haddad", "Brennan"]


def _pick(mask, rate, rng, n_rows):
    """About rate * n_rows positions among the eligible ones, at least one."""
    pool = np.flatnonzero(np.asarray(mask))
    return np.sort(rng.choice(pool, min(len(pool), max(1, round(rate * n_rows))), replace=False))


def _append(df, rows):
    out = pd.concat([df, rows], ignore_index=True)
    return out, np.arange(len(df), len(out))


def schema_change(df, rate, rng):
    col = rng.choice(["closed_date", "borough", "complaint_type", "latitude", "agency", "resolution_description"])
    if rng.random() < 0.5:
        return df.drop(columns=col), {"column": col, "how": "dropped"}
    return df.rename(columns={col: {"latitude": "lat"}.get(col, col.replace("_", "") + "_v2")}), {"column": col, "how": "renamed"}


def type_change(df, rate, rng):
    df, col = df.copy(), rng.choice(["latitude", "longitude", "unique_key", "incident_zip"])
    if col == "incident_zip":
        df[col] = pd.to_numeric(df[col], errors="coerce")  # 11201 -> 11201.0, the classic spreadsheet accident
    else:
        df[col] = df[col].astype(str).where(df[col].notna(), None)
    return df, {"column": col}


def date_format_switch(df, rate, rng):
    """Everything after a switch point arrives in US format. `rate` is ignored: the switch point is random."""
    df, at = df.copy(), int(len(df) * rng.uniform(0.3, 0.9))
    new = pd.to_datetime(df["created_date"].iloc[at:]).dt.strftime("%m/%d/%Y %I:%M:%S %p")
    df["created_date"] = pd.concat([df["created_date"].iloc[:at], new])
    return df, {"rows": np.arange(at, len(df)), "column": "created_date"}


def lat_lon_swapped(df, rate, rng):
    df, rows = df.copy(), _pick(df["latitude"].notna(), rate, rng, len(df))
    df.loc[rows, ["latitude", "longitude"]] = df.loc[rows, ["longitude", "latitude"]].to_numpy()
    return df, {"rows": rows}


def exact_duplicate(df, rate, rng):
    out, rows = _append(df, df.iloc[_pick(np.ones(len(df)), rate, rng, len(df))])
    return out, {"rows": rows}


def near_duplicate(df, rate, rng):
    """The same request again: timestamp moved 1 to 120 s, or text slightly altered. Half arrive under a new key."""
    copies = df.iloc[_pick(df["incident_address"].notna(), rate, rng, len(df))].copy()
    for n, i in enumerate(copies.index):
        if rng.random() < 0.5:
            t = pd.Timestamp(copies.at[i, "created_date"]) + pd.Timedelta(seconds=int(rng.integers(1, 121)))
            copies.at[i, "created_date"] = t.strftime("%Y-%m-%dT%H:%M:%S.000")
        else:
            a = copies.at[i, "incident_address"]
            copies.at[i, "incident_address"] = rng.choice([a.title(), a.replace(" STREET", " ST").replace(" AVENUE", " AVE") + " ", a + " APT " + str(rng.integers(1, 9))])
        if rng.random() < 0.5:
            copies.at[i, "unique_key"] = 90_000_000 + int(rng.integers(0, 9_000_000)) + n
    out, rows = _append(df, copies)
    return out, {"rows": rows}


def null_spike(df, rate, rng):
    """40% nulls in one column for one agency with at least 50 rows; the rest of the batch is untouched."""
    counts = df["agency"].value_counts()
    agency = rng.choice(counts[counts >= 50].index.to_numpy())
    col = rng.choice(["resolution_description", "descriptor", "incident_zip", "latitude", "borough"])
    df, idx = df.copy(), np.flatnonzero(df["agency"] == agency)
    df.loc[rng.choice(idx, int(len(idx) * 0.4), replace=False), col] = None
    return df, {"column": col, "agency": agency}


def closed_before_created(df, rate, rng):
    df, rows = df.copy(), _pick(df["closed_date"].notna(), rate, rng, len(df))
    shift = pd.to_timedelta(rng.uniform(0.05, 60, len(rows)), unit="D")
    df.loc[rows, "closed_date"] = (pd.to_datetime(df.loc[rows, "created_date"]) - shift).dt.strftime("%Y-%m-%dT%H:%M:%S.000")
    return df, {"rows": rows}


def zip_borough_mismatch(df, rate, rng):
    zips = {"MANHATTAN": "10027", "BRONX": "10458", "BROOKLYN": "11215", "QUEENS": "11375", "STATEN ISLAND": "10314"}
    df, rows = df.copy(), _pick(df["borough"].isin(list(zips)) & df["incident_zip"].notna(), rate, rng, len(df))
    for i in rows:
        df.at[i, "incident_zip"] = zips[rng.choice([b for b in zips if b != df.at[i, "borough"]])]
    return df, {"rows": rows}


def complaint_descriptor_mismatch(df, rate, rng):
    """Give a row the descriptor of a different complaint type that never uses it in this batch."""
    df, rows = df.copy(), _pick(df["descriptor"].notna(), rate, rng, len(df))
    pairs = df[["complaint_type", "descriptor"]].dropna().drop_duplicates()
    used = set(map(tuple, pairs.to_numpy()))
    agency_of = df.drop_duplicates("complaint_type").set_index("complaint_type")["agency"]
    for i in rows:
        ct = df.at[i, "complaint_type"]
        while True:
            oct_, desc = pairs.iloc[rng.integers(len(pairs))]
            if agency_of[oct_] != agency_of[ct] and (ct, desc) not in used:
                break
        df.at[i, "descriptor"] = desc
    return df, {"rows": rows}


def resolution_contradicts_status(df, rate, rng):
    """Half reuse a real sentence belonging to the other state, half use wording never seen in the data."""
    df, rows = df.copy(), _pick(df[TEXT].notna() & df["status"].isin(["Closed"]), rate, rng, len(df))
    real_open = "The following complaint conditions are still open. HPD may attempt to contact you to verify the correction of the condition or may conduct an inspection."
    real_done = ["The Department of Transportation inspected this complaint and repaired the problem.", "The Department of Sanitation collected the requested items."]
    novel = []
    for i in rows:
        is_novel, to_open = rng.random() < 0.5, rng.random() < 0.5
        novel.append(is_novel)
        if to_open:
            df.at[i, "status"] = rng.choice(["Open", "In Progress"])
            df.at[i, TEXT] = rng.choice(NOVEL_DONE if is_novel else real_done)
        else:
            df.at[i, TEXT] = rng.choice(NOVEL_OPEN) if is_novel else real_open
    return df, {"rows": rows, "kind": np.where(novel, "new wording", "known wording")}


def personal_data(df, rate, rng):
    """Phone (555-01xx), email (example.com) or a bare name added to the resolution text."""
    df, rows = df.copy(), _pick(df[TEXT].notna(), rate, rng, len(df))
    kinds = []
    for i in rows:
        f, l = rng.choice(FIRST), rng.choice(LAST)
        kind = rng.choice(["phone", "email", "name"])
        n = f"{rng.integers(100, 200):04d}"
        phone = rng.choice([f"917-555-{n}", f"(646) 555-{n}", f"718 555 {n}", f"917555{n}", f"+1 347.555.{n}"])
        add = {"phone": rng.choice([f"Call back {phone}.", f"Tenant cell {phone}."]),
               "email": f"Follow up with {f.lower()}.{l.lower()}@example.com.",
               "name": rng.choice([f"Spoke with {f} {l} in 4B.", f"Resident {f} {l} confirmed.", f"Mr. {l} was not home.", f"Access given by {f} {l}."])}[kind]
        df.at[i, TEXT] = f"{df.at[i, TEXT]} {add}"
        kinds.append(kind)
    return df, {"rows": rows, "kind": np.array(kinds)}


PROBLEMS = {  # in the brief's order, a to l
    "schema_change": schema_change, "type_change": type_change, "date_format_switch": date_format_switch,
    "lat_lon_swapped": lat_lon_swapped, "exact_duplicate": exact_duplicate, "near_duplicate": near_duplicate,
    "null_spike": null_spike, "closed_before_created": closed_before_created, "zip_borough_mismatch": zip_borough_mismatch,
    "complaint_descriptor_mismatch": complaint_descriptor_mismatch,
    "resolution_contradicts_status": resolution_contradicts_status, "personal_data": personal_data,
}
BATCH_LEVEL = {"schema_change", "type_change", "null_spike"}


def inject(df: pd.DataFrame, problem: str, rate: float = 0.01, rng=None):
    if not 0 < rate <= 1:
        raise ValueError("rate must be in (0, 1]")
    return PROBLEMS[problem](df, rate, rng or np.random.default_rng(0))
