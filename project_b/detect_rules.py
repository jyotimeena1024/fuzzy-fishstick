"""Detector family (a): declarative rules. Each is a fixed statement about the feed that needs no training,
except two allow-lists (phone numbers the city prints, complaint/descriptor pairs) read from the reference half-year."""
import re

import numpy as np
import pandas as pd

from project_b.alerts import Alert, batch_alert, row_alert
from project_b.data import OPEN_STATES
from project_b.schema import COLUMNS

ISO = r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{3})?"
DATES = [c for c, t in COLUMNS.items() if t == "timestamp"]
LAT, LON = (40.45, 40.95), (-74.30, -73.65)  # New York City
ZIP3 = {"100": "MANHATTAN", "101": "MANHATTAN", "102": "MANHATTAN", "103": "STATEN ISLAND", "104": "BRONX", "112": "BROOKLYN",
        "110": "QUEENS", "111": "QUEENS", "113": "QUEENS", "114": "QUEENS", "116": "QUEENS"}
ZIP_EXCEPTIONS = {("10463", "MANHATTAN")}  # Marble Hill: part of Manhattan, served from a Bronx post office
MAX_NULL = {"resolution_description": 0.10, "descriptor": 0.10, "incident_zip": 0.10, "latitude": 0.10, "longitude": 0.10, "borough": 0.0,
            "agency": 0.0, "complaint_type": 0.0, "status": 0.0, "created_date": 0.0}
SAYS_OPEN = re.compile(r"\bstill open\b|\bremains open\b|\bstill pending\b|\bin progress\b|\bnot yet\b|\bhas been submitted\b", re.I)
SAYS_DONE = re.compile(r"\b(?:repaired|fixed|corrected|resolved|completed|collected|closed)\b(?! your)", re.I)
NOT_DONE = re.compile(r"\b(?:once|until|when|if|to be|will|cannot|not|completed form)\b", re.I)
PHONE = re.compile(r"(?:\+?1[ .-]?)?\(?\b\d{3}\)?[ .-]{0,2}\d{3}[ .-]?\d{4}\b")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]*\w", re.ASCII)  # ASCII: the raw data has broken characters glued to addresses
NAME = re.compile(r"\b(?:Mr|Mrs|Ms|Dr)\. [A-Z][a-z]+|\b(?:[Tt]enant|[Cc]aller|[Rr]esident|[Ss]poke (?:with|to)) [A-Z][a-z]+ [A-Z][a-z]+")


def digits(s: str) -> str:
    return re.sub(r"\D", "", s)[-10:]


def says_done(text: str) -> bool:
    """A completion word in a sentence that is not conditional or negated."""
    return any(SAYS_DONE.search(s) and not NOT_DONE.search(s) for s in re.split(r"(?<=[.!?])\s+", text))


def contradicts(status: str, text: str) -> bool:
    return bool(SAYS_OPEN.search(text)) if status == "Closed" else status in OPEN_STATES and says_done(text)


def personal(text: str, public: set[str]) -> str | None:
    for m in PHONE.finditer(text):
        if digits(m.group()) not in public:
            return m.group()
    for m in EMAIL.finditer(text):
        if not m.group().lower().endswith(".gov"):
            return m.group()
    m = NAME.search(text)
    return m.group() if m else None


def by_distinct(values: pd.Series, test) -> np.ndarray:
    """Apply a Python test once per distinct value. The city uses ~800 templates for 3M rows, so this is the speed trick."""
    codes, uniques = pd.factorize(values)
    hit = np.array([bool(test(u)) for u in uniques] + [False])  # code -1 (null) -> last slot
    return hit[codes]


class Rules:
    def __init__(self, ref: pd.DataFrame):
        texts = ref["resolution_description"].dropna().unique()
        self.public = {digits(m.group()) for t in texts for m in PHONE.finditer(t)}
        self.pairs = set(map(tuple, ref[["complaint_type", "descriptor"]].dropna().drop_duplicates().to_numpy()))

    def schema_change(self, d) -> list[Alert]:
        gone, extra = [c for c in COLUMNS if c not in d], [c for c in d if c not in COLUMNS]
        return [batch_alert("schema_change", c, f"column missing, unexpected columns: {extra or 'none'}", f"a column named {c}") for c in gone]

    def type_change(self, d):
        out = []
        for c, t in COLUMNS.items():
            if c in d and d[c].notna().any():
                numeric = pd.api.types.is_numeric_dtype(d[c])
                if numeric != (t in ("int", "float")):
                    out.append(batch_alert("type_change", c, f"{'numbers' if numeric else 'text'} such as {d[c].dropna().iloc[0]!r}", t))
        return out

    def date_format_switch(self, d):
        out = []
        for c in DATES:
            if c in d:
                bad = d[c].notna() & ~d[c].astype(str).str.fullmatch(ISO)
                out += row_alert("date_format_switch", c, bad, lambda i, c=c: repr(d[c].iloc[i]), "YYYY-MM-DDThh:mm:ss")
        return out

    def lat_lon_swapped(self, d):
        lat, lon = (pd.to_numeric(d[c], errors="coerce") for c in ("latitude", "longitude"))
        return row_alert("lat_lon_swapped", "latitude", lat.between(*LON) & lon.between(*LAT), lambda i: f"lat {lat.iloc[i]:.3f}, lon {lon.iloc[i]:.3f}", f"lat in {LAT}, lon in {LON}")

    def exact_duplicate(self, d):
        return row_alert("exact_duplicate", "all columns", d.duplicated(), lambda i: f"unique_key {d['unique_key'].iloc[i]} repeated in full", "each request once")

    def near_duplicate(self, d):
        """Same key with different content, or same complaint at the same spot within two minutes
        with the same outcome fields. Two neighbours calling about one noise differ in at least one of those."""
        t = pd.to_datetime(d["created_date"], errors="coerce", format="ISO8601")
        same_key = d["unique_key"].duplicated() & ~d.duplicated()
        place = [d[c].astype(str) for c in ("agency", "complaint_type", "descriptor", "latitude", "longitude", "closed_date", "resolution_action_updated_date", "open_data_channel_type", "location_type")]
        order = pd.DataFrame({"t": t}).assign(**{f"k{i}": p.to_numpy() for i, p in enumerate(place)})
        order = order.sort_values([c for c in order if c != "t"] + ["t"])
        same_place = (order.drop(columns="t") == order.drop(columns="t").shift()).all(axis=1)
        close = same_place & (order["t"].diff() <= pd.Timedelta(minutes=2))
        pair = np.zeros(len(d), bool)
        pos = order.index.to_numpy()
        hit = np.flatnonzero(close.to_numpy())
        pair[np.maximum(pos[hit], pos[hit - 1])] = True  # flag the one that arrived later
        pair &= d["latitude"].notna().to_numpy() & ~d.duplicated().to_numpy()
        return row_alert("near_duplicate", "unique_key, created_date", same_key.to_numpy() | pair, lambda i: f"{d['complaint_type'].iloc[i]} at {d['incident_address'].iloc[i]} again", "no repeat of one complaint at one place within 2 minutes")

    def null_spike(self, d):
        out = []
        for c, limit in MAX_NULL.items():
            if c in d and (share := d[c].isna().mean()) > limit:
                out.append(batch_alert("null_spike", c, f"{share:.1%} null", f"at most {limit:.0%}"))
        return out

    def closed_before_created(self, d):
        a, b = (pd.to_datetime(d[c], errors="coerce", format="ISO8601") for c in ("created_date", "closed_date"))
        return row_alert("closed_before_created", "closed_date", b < a, lambda i: f"closed {b.iloc[i]}, created {a.iloc[i]}", "closed on or after created")

    def zip_borough_mismatch(self, d):
        z = d["incident_zip"].astype(str).str[:5]
        want = z.str[:3].map(ZIP3)
        bad = want.notna() & d["borough"].isin(set(ZIP3.values())) & (want != d["borough"])
        for zc, b in ZIP_EXCEPTIONS:
            bad &= ~((z == zc) & (d["borough"] == b))
        return row_alert("zip_borough_mismatch", "incident_zip", bad, lambda i: f"ZIP {z.iloc[i]} with {d['borough'].iloc[i]}", "ZIP in the stated borough")

    def complaint_descriptor_mismatch(self, d):
        key = pd.Series(list(zip(d["complaint_type"], d["descriptor"])), index=d.index).where(d["descriptor"].notna())
        return row_alert("complaint_descriptor_mismatch", "descriptor", by_distinct(key, lambda p: p not in self.pairs), lambda i: repr(key.iloc[i]), "a pair on the allow-list")

    def resolution_contradicts_status(self, d):
        key = pd.Series(list(zip(d["status"], d["resolution_description"])), index=d.index).where(d["resolution_description"].notna())
        return row_alert("resolution_contradicts_status", "resolution_description", by_distinct(key, lambda p: contradicts(*p)), lambda i: f"status {key.iloc[i][0]} with \"{key.iloc[i][1][:90]}\"", "text that fits the status")

    def personal_data(self, d):
        out = []
        for c in ("resolution_description", "descriptor"):
            out += row_alert("personal_data", c, by_distinct(d[c], lambda t: personal(t, self.public)), lambda i, c=c: f"\"{personal(d[c].iloc[i], self.public)}\"", "no personal phone, email or name")
        return out
