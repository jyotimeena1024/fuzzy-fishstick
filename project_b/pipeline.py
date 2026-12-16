"""The hybrid pipeline: rules on every row, statistics per batch, an LLM only on resolution texts nobody has seen before.

Verdicts are remembered per distinct value, so a sentence an agency uses a million times is judged once.
"""
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from common import llm
from project_b import detect_llm
from project_b.alerts import Alert, row_alert
from project_b.detect_rules import Rules, by_distinct, contradicts, personal
from project_b.detect_stats import Stats

ROW_RULES = ("date_format_switch", "lat_lon_swapped", "exact_duplicate", "near_duplicate", "closed_before_created", "zip_borough_mismatch")
STAT_CHECKS = ("null_spike", "complaint_descriptor_mismatch")
THRESHOLD = 0.5


@dataclass
class Pipeline:
    rules: Rules
    stats: Stats
    ask_llm: bool = True
    verdicts: dict = field(default_factory=dict)  # (status, text) -> {question: bool}, kept between batches
    calls: list = field(default_factory=list)     # LLM call records, for cost
    skipped: list = field(default_factory=list)   # (check, reason) so a gap is never silent

    def __post_init__(self):
        self.known = set(self.stats.text_status)  # (text, status) pairs of the reference half-year, screened by the rules below

    def _text(self, status, text, kind):
        if (text, status) in self.known:
            return False
        if (status, text) not in self.verdicts:
            if not self.ask_llm:
                return False
            a, rec = detect_llm.judge_text(status, text)
            self.calls.append(rec)
            self.verdicts[status, text] = {k: v > THRESHOLD for k, v in a.items()}
        return self.verdicts[status, text][kind]

    def run(self, d: pd.DataFrame) -> list[Alert]:
        out = self.rules.schema_change(d) + self.rules.type_change(d)
        broken = {a.column for a in out}
        for name in ROW_RULES:
            out += self._guard(name, lambda n=name: getattr(self.rules, n)(d), broken)
        for name in STAT_CHECKS:
            out += self._guard(name, lambda n=name: getattr(self.stats, n)(d), broken)
        out += self._guard("free_text", lambda: self._texts(d), broken)
        return out

    def _guard(self, name, check, broken):
        """A missing or mistyped column already raised an alert; the checks that need it are skipped and recorded."""
        try:
            return check()
        except (KeyError, TypeError, ValueError, AttributeError) as e:
            if not broken:
                raise
            self.skipped.append((name, f"{type(e).__name__} after damage to {sorted(broken)}"))
            return []

    def _texts(self, d):
        col = "resolution_description"
        key = pd.Series(list(zip(d["status"], d[col])), index=d.index).where(d[col].notna())
        why = lambda i: f"status {key.iloc[i][0]} with \"{key.iloc[i][1][-110:]}\""
        c = by_distinct(key, lambda p: contradicts(*p) or self._text(*p, "contradiction"))
        p = by_distinct(key, lambda p: personal(p[1], self.rules.public) is not None or self._text(*p, "personal"))
        return (row_alert("resolution_contradicts_status", col, c, why, "text that fits the status")
                + row_alert("personal_data", col, p, why, "no private person's name, phone or email"))

    @property
    def usd(self) -> float:
        return sum(map(llm.cost_usd, self.calls))


def flagged_rows(alerts, problem) -> np.ndarray:
    rows = [a.rows for a in alerts if a.problem == problem]
    return np.unique(np.concatenate(rows)) if rows else np.array([], int)
