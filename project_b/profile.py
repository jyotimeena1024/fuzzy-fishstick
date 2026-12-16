"""Task 1: quality problems that already exist in the 2023 data, with counts and a real example each."""
import re

import pandas as pd

from project_b.data import DONE_TEXTS, OPEN_STATES, STILL_OPEN, load
from project_b.detect_rules import ZIP3, ZIP_EXCEPTIONS


def issues() -> tuple[int, list[dict]]:
    d = load()
    created, closed = (pd.to_datetime(d[c], errors="coerce") for c in ("created_date", "closed_date"))
    text, z = d["resolution_description"].fillna(""), d["incident_zip"]
    out = []

    def add(name, mask, example, note=""):
        mask = mask.fillna(False).astype(bool)
        n = int(mask.sum())
        row = d[mask].iloc[0] if n else None
        out.append({"issue": name, "rows": n, "share": n / len(d), "example": example(row) if n else "", "note": note})

    by = lambda m: ", ".join(f"{a} {n:,}" for a, n in d.loc[m, "agency"].value_counts().head(3).items())
    cut = lambda s, n=110: re.sub(r"\s+", " ", str(s))[:n]

    neg = closed < created
    add("Closed before it was created", neg, lambda r: f"#{r.unique_key}: created {r.created_date[:16]}, closed {r.closed_date[:16]}", by(neg))
    zero = closed == created
    add("Closed in the same second it was created", zero, lambda r: f"#{r.unique_key}: both {r.created_date[:19]}", by(zero) + ". Drags down average resolution time")
    m = d["status"].eq("Closed") & closed.isna()
    add("Status Closed but no closed date", m, lambda r: f"#{r.unique_key} ({r.agency})", by(m))
    m = ~d["status"].eq("Closed") & closed.notna()
    add("Closed date present but status is not Closed", m, lambda r: f"#{r.unique_key}: {r.status}, closed {r.closed_date[:10]}", by(m))
    m = d["status"].eq("Closed") & text.str.contains(STILL_OPEN)
    add("Status Closed, text says the complaint is still open", m, lambda r: f"#{r.unique_key}: \"...{cut(re.search(r'.{0,60}(?:' + STILL_OPEN + ')', r.resolution_description, re.S).group())}\"", by(m))
    m = d["status"].isin(OPEN_STATES) & text.str.contains(DONE_TEXTS)
    add("Status not closed, text says the work is done", m, lambda r: f"#{r.unique_key} is {r.status}: \"{cut(r.resolution_description)}\"", by(m))
    m = d["status"].eq("Unspecified")
    add("Status is \"Unspecified\"", m, lambda r: f"#{r.unique_key} ({r.agency})", by(m))
    m = d.duplicated([c for c in d.columns if c != "unique_key"], keep="first")
    add("Same request filed again: every field equal except the key", m, lambda r: f"#{r.unique_key}: {r.complaint_type}, {r.agency}", by(m))
    m = text.str.contains("\ufffd|[\x80-\x9f]")
    add("Broken characters in the resolution text", m, lambda r: "\"" + re.search(r".{0,25}(?:\ufffd|[\x80-\x9f]).{0,15}", r.resolution_description).group().encode("ascii", "backslashreplace").decode() + "\"", f"{d.loc[m, 'resolution_description'].nunique()} templates")
    lower = d["complaint_type"].str.lower()
    spell = d.groupby(lower)["complaint_type"].nunique()
    both = set(spell[spell > 1].index)
    m = lower.isin(both) & ~d["complaint_type"].str.isupper()
    add("One complaint type spelled in two cases", m, lambda r: f"\"{r.complaint_type}\" and \"{r.complaint_type.upper()}\"", f"{len(both)} types split in any GROUP BY; minority spelling counted")
    add("Borough \"Unspecified\"", d["borough"].eq("Unspecified"), lambda r: f"#{r.unique_key} ({r.agency}, {r.complaint_type})", by(d["borough"].eq("Unspecified")))
    add("No coordinates", d["latitude"].isna(), lambda r: f"#{r.unique_key} ({r.agency})", by(d["latitude"].isna()))
    add("No ZIP code", z.isna(), lambda r: f"#{r.unique_key} ({r.agency})", by(z.isna()))
    m = z.eq("12345") | (z.notna() & ~z.astype(str).str.fullmatch(r"\d{5}"))
    add("Placeholder ZIP (12345, N/A, na)", m, lambda r: f"#{r.unique_key}: \"{r.incident_zip}\"", "")
    want = z.str[:3].map(ZIP3)
    m = want.notna() & ~d["borough"].eq("Unspecified") & (want != d["borough"])
    for zc, b in ZIP_EXCEPTIONS:
        m &= ~(z.eq(zc) & d["borough"].eq(b))
    add("ZIP does not belong to the borough", m, lambda r: f"#{r.unique_key}: {r.incident_zip} in {r.borough}", "Marble Hill (10463, Manhattan) is legitimate and excluded")
    add("No descriptor", d["descriptor"].isna(), lambda r: f"#{r.unique_key}: {r.complaint_type}", by(d["descriptor"].isna()))
    add("No resolution text", d["resolution_description"].isna(), lambda r: f"#{r.unique_key} ({r.agency})", by(d["resolution_description"].isna()))
    return len(d), sorted(out, key=lambda x: -x["rows"])


def cardinality() -> dict:
    """Why a per-value LLM check is affordable: the free text is mostly templates."""
    d = load()
    first, second = load(1, 6), load(7, 12)
    known_text, known_pair = set(zip(first.status, first.resolution_description.fillna(""))), set(zip(first.complaint_type, first.descriptor.fillna("")))
    new_text = {p for p in zip(second.status, second.resolution_description.fillna(""))} - known_text
    new_pair = {p for p in zip(second.complaint_type, second.descriptor.fillna(""))} - known_pair
    return {"rows": len(d), "distinct_resolution_texts": int(d.resolution_description.nunique()),
            "distinct_complaint_descriptor_pairs": int(d.groupby(["complaint_type", "descriptor"], dropna=False).ngroups),
            "second_half_rows": len(second), "new_status_text_pairs_in_second_half": len(new_text), "new_complaint_descriptor_pairs_in_second_half": len(new_pair)}
