import numpy as np
import pandas as pd
import pytest

from project_b import detect_llm
from project_b.data import FULL, clean_batches, reference
from project_b.detect_rules import Rules, contradicts, personal
from project_b.detect_stats import Stats
from project_b.inject import BATCH_LEVEL, PROBLEMS, inject
from project_b.pipeline import Pipeline, flagged_rows

pytestmark = pytest.mark.skipif(not FULL.exists(), reason="run python -m project_b.download first")


@pytest.fixture(scope="module")
def detectors():
    ref = reference()
    return Rules(ref), Stats(ref)


def test_twelve_problems_and_injector_is_controlled():
    assert len(PROBLEMS) == 12
    b = clean_batches()[0]
    before = b.copy()
    for p in PROBLEMS:
        for rate in (0.005, 0.02):
            bad, truth = inject(b, p, rate, np.random.default_rng(1))
            if p not in BATCH_LEVEL and p != "date_format_switch":
                assert len(truth["rows"]) == round(rate * len(b)), p
            again, _ = inject(b, p, rate, np.random.default_rng(1))
            pd.testing.assert_frame_equal(bad, again)
    pd.testing.assert_frame_equal(b, before)  # the clean batch is never modified


@pytest.mark.parametrize("problem", ["schema_change", "type_change", "date_format_switch", "lat_lon_swapped", "exact_duplicate", "closed_before_created", "zip_borough_mismatch"])
def test_rules_are_perfect_where_we_rely_on_them(detectors, problem):
    from project_b.evaluate import measure
    r = measure(detectors[0], problem)
    assert r["detection"] == 1 and r["false_rows_per_100k"] == 0


def test_contradiction_and_personal_rules():
    assert contradicts("Closed", "The original complaint is still open.")
    assert contradicts("Open", "The Department inspected this complaint and repaired the problem.")
    assert not contradicts("Open", "More information will be available once the condition is resolved.")
    public = {"2126399675"}
    assert personal("Call (212) 639-9675.", public) is None
    assert personal("Call 917-555-0123.", public) == "917-555-0123"
    assert personal("Write to contact@dec.ny.gov", public) is None


def test_pipeline_asks_once_per_new_value_and_survives_missing_columns(detectors, monkeypatch):
    asked = []
    def fake(status, text):
        asked.append(text)
        return {"contradiction": 0.9, "personal": 0.1}, {"model": "gemini-decision-2", "in_tokens": 1, "out_tokens": 0}
    monkeypatch.setattr(detect_llm, "judge_text", fake)
    b = clean_batches()[0].copy()
    b.loc[:9, "resolution_description"], b.loc[:9, "status"] = "Nobody has visited yet.", "Closed"
    pipe = Pipeline(*detectors)
    assert set(range(10)) <= set(flagged_rows(pipe.run(b), "resolution_contradicts_status"))
    pipe.run(b)
    assert asked.count("Nobody has visited yet.") == 1
    for col in b.columns:
        alerts = pipe.run(b.drop(columns=col))
        assert any(a.problem == "schema_change" and a.column == col for a in alerts)
