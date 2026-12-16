"""Detector family (b): statistics and small ML models, fitted on January to June. No domain rules are written here."""
import re

import numpy as np
import pandas as pd
from scipy.stats import binom
from sklearn.ensemble import HistGradientBoostingClassifier

from project_b.alerts import batch_alert, row_alert
from project_b.detect_rules import by_distinct
from project_b.schema import COLUMNS

DATES = [c for c, t in COLUMNS.items() if t == "timestamp"]


def shape(v) -> str:
    """'2023-07-04T10:00:00.000' -> '9-9-9T9:9:9.9': the pattern of a value, not the value."""
    return re.sub(r"[A-Za-z]+", "A", re.sub(r"\d+", "9", str(v)))


def kinds(s: pd.Series) -> str:
    return "number" if pd.api.types.is_numeric_dtype(s) else "text"


def seconds(s) -> np.ndarray:
    return (pd.to_datetime(s, errors="coerce", format="ISO8601") - pd.Timestamp("2023-01-01")).dt.total_seconds().to_numpy(float)


def pair_features(d: pd.DataFrame):
    """Neighbouring requests for the same complaint type and agency, sorted by place then time."""
    lat, lon = (pd.to_numeric(d[c], errors="coerce").to_numpy() for c in ("latitude", "longitude"))
    ct = pd.factorize(d["complaint_type"])[0]
    t = seconds(d["created_date"])
    order = np.lexsort((t, lon, lat, ct))
    a, b = order[:-1], order[1:]
    keep = (ct[a] == ct[b]) & ~np.isnan(lat[a]) & (np.abs(lat[a] - lat[b]) < 2e-4) & (np.abs(lon[a] - lon[b]) < 2e-4)
    a, b = a[keep], b[keep]

    def same(c):
        v = d[c].astype(str).to_numpy()
        return (v[a] == v[b]).astype(float)

    x = np.column_stack([np.log1p(np.nan_to_num(np.abs(t[a] - t[b]), nan=1e7)), same("descriptor"), same("closed_date"),
                         same("resolution_action_updated_date"), same("open_data_channel_type"), same("location_type"), same("unique_key")])
    return np.maximum(a, b), x


class Stats:
    def __init__(self, ref: pd.DataFrame):
        from project_b.data import known_defects
        from project_b.inject import near_duplicate

        self.kind = {c: kinds(ref[c]) for c in COLUMNS}
        # between-day spread matters more than sampling noise, so the null-rate bound uses daily rates
        day = ref["created_date"].str[:10]
        self.null = {}
        for c in ("resolution_description", "descriptor", "incident_zip", "latitude", "borough"):
            daily = ref[c].isna().groupby([ref["agency"], day]).mean().groupby("agency")
            self.null[c] = (daily.mean().to_dict(), daily.quantile(0.99).to_dict())
        self.shapes = {c: set(map(shape, ref[c].dropna().sample(50_000, random_state=0))) for c in DATES}
        self.geo = {c: (ref[c].median(), (ref[c] - ref[c].median()).abs().median() * 1.4826) for c in ("latitude", "longitude")}
        hours = (seconds(ref["closed_date"]) - seconds(ref["created_date"])) / 3600
        self.min_hours = pd.Series(hours).groupby(ref["agency"].to_numpy()).quantile(0.001).to_dict()
        zb = ref.groupby(["incident_zip", "borough"]).size()
        self.zip_share = (zb / zb.groupby(level=0).transform("sum")).to_dict()
        self.zip_n = zb.groupby(level=0).sum().to_dict()
        pairs = ref.groupby(["complaint_type", "descriptor"]).size()
        self.pair_n, self.ct_n, self.desc_n = pairs.to_dict(), pairs.groupby(level=0).sum().to_dict(), pairs.groupby(level=1).sum().to_dict()
        st = ref.groupby(["resolution_description", "status"]).size()
        self.text_status = (st / st.groupby(level=0).transform("sum")).to_dict()
        self.text_n = st.groupby(level=0).sum().to_dict()
        # near-duplicates: gradient-boosted trees on neighbouring pairs, trained on injected copies in reference data
        train = ref.sort_values("created_date", ignore_index=True).iloc[200_000:300_000]
        train = train[~known_defects(train)].reset_index(drop=True)  # real duplicates would be labelled "not a duplicate"
        bad, truth = near_duplicate(train, 0.02, np.random.default_rng(7))
        where, x = pair_features(bad)
        self.pair_model = HistGradientBoostingClassifier(max_iter=100, random_state=0).fit(x, np.isin(where, truth["rows"]))

    def schema_change(self, d):
        """A column that vanished looks like one that went 100% null."""
        return [batch_alert("schema_change", c, "100% null", "values, as in the reference period") for c in COLUMNS if c not in d]

    def type_change(self, d):
        return [batch_alert("type_change", c, f"{kinds(d[c])} values", f"{self.kind[c]} values in the reference period")
                for c in COLUMNS if c in d and d[c].notna().any() and kinds(d[c]) != self.kind[c]]

    def date_format_switch(self, d):
        out = []
        for c in DATES:
            s = d[c].astype(object).where(d[c].notna(), None)
            bad = np.array([v is not None and shape(v) not in self.shapes[c] for v in s])
            out += row_alert("date_format_switch", c, bad, lambda i, s=s: f"pattern {shape(s.iloc[i])}", f"one of {sorted(self.shapes[c])[:2]}")
        return out

    def lat_lon_swapped(self, d):
        z = {c: ((pd.to_numeric(d[c], errors="coerce") - m) / s).abs() for c, (m, s) in self.geo.items()}
        return row_alert("lat_lon_swapped", "latitude", (z["latitude"] > 8) & (z["longitude"] > 8), lambda i: f"{z['latitude'].iloc[i]:.0f} robust deviations from the median", "under 8")

    def exact_duplicate(self, d):
        """Row-hash collisions; the reference period has none on the full row."""
        h = pd.util.hash_pandas_object(d.astype(str), index=False)
        return row_alert("exact_duplicate", "row hash", h.duplicated(), lambda i: f"hash seen {int((h == h.iloc[i]).sum())} times", "unique rows")

    def near_duplicate(self, d):
        where, x = pair_features(d)
        p = np.zeros(len(d))
        if len(x):
            np.maximum.at(p, where, self.pair_model.predict_proba(x)[:, 1])
        p[d.duplicated().to_numpy()] = 0
        return row_alert("near_duplicate", "several", p > 0.5, lambda i: f"model score {p[i]:.2f}", "below 0.50")

    def null_spike(self, d):
        out, n = [], d.groupby("agency").size()
        for c, (mean, high) in self.null.items():
            nulls = d[c].isna().groupby(d["agency"]).sum()
            for ag, k in nulls.items():
                base = max(high.get(ag, 0.05), mean.get(ag, 0.05), 0.02)
                if n[ag] >= 30 and k / n[ag] > base + 0.10 and binom.sf(k - 1, n[ag], base) < 1e-6:
                    out.append(batch_alert("null_spike", c, f"{k / n[ag]:.0%} null for agency {ag} ({k} of {n[ag]})", f"about {mean.get(ag, 0):.1%}, 99% of days under {base:.0%}"))
        return out

    def closed_before_created(self, d):
        hours = (seconds(d["closed_date"]) - seconds(d["created_date"])) / 3600
        floor = d["agency"].map(self.min_hours).fillna(0).to_numpy()
        return row_alert("closed_before_created", "closed_date", hours < np.minimum(floor, 0) - 1e-9, lambda i: f"{hours[i]:.1f} hours to close", f"no less than this agency's 0.1% quantile")

    def zip_borough_mismatch(self, d):
        key = pd.Series(list(zip(d["incident_zip"], d["borough"])), index=d.index).where(d["incident_zip"].notna() & (d["borough"] != "Unspecified"))
        return row_alert("zip_borough_mismatch", "incident_zip", by_distinct(key, lambda p: self.zip_n.get(p[0], 0) >= 100 and self.zip_share.get(p, 0) < 0.01),
                         lambda i: f"{key.iloc[i]} seen in {self.zip_share.get(key.iloc[i], 0):.2%} of that ZIP's requests", "at least 1%")

    def complaint_descriptor_mismatch(self, d):
        """Both values are common but were never seen together. A brand-new type or descriptor is not flagged."""
        key = pd.Series(list(zip(d["complaint_type"], d["descriptor"])), index=d.index).where(d["descriptor"].notna())
        odd = lambda p: p not in self.pair_n and self.ct_n.get(p[0], 0) >= 100 and self.desc_n.get(p[1], 0) >= 100
        return row_alert("complaint_descriptor_mismatch", "descriptor", by_distinct(key, odd), lambda i: f"{key.iloc[i]} never seen together", "a combination seen before")

    def resolution_contradicts_status(self, d):
        key = pd.Series(list(zip(d["resolution_description"], d["status"])), index=d.index).where(d["resolution_description"].notna())
        return row_alert("resolution_contradicts_status", "status", by_distinct(key, lambda p: self.text_n.get(p[0], 0) >= 20 and self.text_status.get(p, 0) < 0.02),
                         lambda i: f"status {key.iloc[i][1]} for a text that has it in {self.text_status.get(key.iloc[i], 0):.1%} of cases", "at least 2%")

    def personal_data(self, d):
        """Agencies paste standard sentences, so text never seen before is suspicious."""
        out = []
        for c, known in (("resolution_description", self.text_n), ("descriptor", self.desc_n)):
            out += row_alert("personal_data", c, by_distinct(d[c], lambda t: t not in known), lambda i, c=c: f"new text \"{str(d[c].iloc[i])[-60:]}\"", "a sentence seen in the reference period")
        return out
