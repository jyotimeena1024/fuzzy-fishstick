"""Measure rule and statistical detectors: detection on injected batches, false alarms on clean ones, speed, clarity."""
import time
import zlib

import numpy as np
import pandas as pd

from project_b.data import clean_batches
from project_b.inject import BATCH_LEVEL, PROBLEMS, inject


def clarity(a) -> int:
    """0 to 3: names the column, shows what was found, says what was expected."""
    return bool(a.column and a.column not in ("several", "row hash")) + bool(a.observed) + bool(a.expected)


def rng_for(problem: str, batch: int, rate: float) -> np.random.Generator:
    return np.random.default_rng([zlib.crc32(problem.encode()), batch, int(rate * 1e6)])


def hit_batch(alerts, truth) -> bool:
    """A batch-level alert counts only if it names the damaged column (and the agency, when the alert gives one)."""
    return any(a.column == truth["column"] and ("agency " not in a.observed or truth.get("agency") is None or f"agency {truth['agency']} " in a.observed) for a in alerts)


def measure(detector, problem: str, rate: float = 0.01) -> dict:
    check = getattr(detector, problem)
    found = total = 0
    kinds, clear = {}, []
    for i, b in enumerate(clean_batches()):
        bad, truth = inject(b, problem, rate, rng_for(problem, i, rate))
        alerts = check(bad)
        clear += [clarity(a) for a in alerts]
        if problem in BATCH_LEVEL:
            found, total = found + hit_batch(alerts, truth), total + 1
            continue
        rows = np.unique(np.concatenate([a.rows for a in alerts])) if alerts else np.array([], int)
        hit = np.isin(truth["rows"], rows)
        found, total = found + hit.sum(), total + len(hit)
        for k in np.unique(truth.get("kind", [])):
            h = hit[truth["kind"] == k]
            f, t = kinds.get(str(k), (0, 0))
            kinds[str(k)] = (f + int(h.sum()), t + len(h))
    false_rows = false_batches = 0
    for b in clean_batches():
        alerts = check(b)
        false_batches += bool(alerts)
        false_rows += len(np.unique(np.concatenate([a.rows for a in alerts]))) if alerts else 0
    n = sum(map(len, clean_batches()))
    return {"detection": found / total, "found": int(found), "injected": int(total), "false_rows_per_100k": false_rows / n * 1e5,
            "false_batches": false_batches / len(clean_batches()), "by_kind": {k: f / t for k, (f, t) in kinds.items()},
            "clarity": float(np.mean(clear)) if clear else None}


def throughput(detector, problem: str, frame: pd.DataFrame) -> float:
    """Rows per second, best of 3, on one core."""
    best = min(_timed(getattr(detector, problem), frame) for _ in range(3))
    return len(frame) / best


def _timed(fn, x):
    t = time.perf_counter()
    fn(x)
    return time.perf_counter() - t


def all_deterministic(rules, stats, frame) -> dict:
    return {name: {p: measure(det, p) | {"rows_per_s": throughput(det, p, frame)} for p in PROBLEMS} for name, det in (("rules", rules), ("stats", stats))}


# --- LLM review and the hybrid pipeline (replayed from llm_cache) ---

def review_trials(per_problem: int = 4, clean: int = 8) -> dict:
    """Family (c): one general prompt over 30-row samples."""
    from common import llm
    from project_b.detect_llm import build_sample, review_sample

    batches, recs = clean_batches(), []
    found, total, false_rows, false_calls = ({p: 0 for p in PROBLEMS} for _ in range(4))
    clean_rows, clear = 0, {p: [] for p in PROBLEMS}
    jobs = [(p, i) for p in PROBLEMS for i in range(per_problem)] + [(None, i) for i in range(clean)]
    for problem, i in jobs:
        sample, truth = build_sample(batches[(i * 5 + len(problem or "")) % len(batches)], problem, i)
        findings, rec = review_sample(sample)
        recs.append(rec)
        if problem in BATCH_LEVEL:
            total[problem] += 1
            found[problem] += any(f["problem"] == problem and (f["column"] == truth["column"] or truth["column"] in f["explanation"]) for f in findings)
        elif problem:
            total[problem] += len(truth["rows"])
            named = {r for f in findings if f["problem"] == problem for r in f["rows"]}
            originals = truth["originals"] or truth["rows"].tolist()  # the sample is shuffled, so either copy of a pair is a right answer
            found[problem] += sum(r in named or o in named for r, o in zip(truth["rows"].tolist(), originals))
        bad_rows = set(truth.get("rows", np.array([], int)).tolist()) | set(truth.get("originals", []))
        clean_rows += len(sample) - len(bad_rows)
        for f in findings:
            if f["problem"] != problem:
                false_calls[f["problem"]] += problem is None
            if f["problem"] != problem or problem not in BATCH_LEVEL:
                false_rows[f["problem"]] += len(set(f["rows"]) - bad_rows)
            if f["problem"] == problem and f["rows"] and f["rows"][0] < len(sample):
                row = sample.iloc[f["rows"][0]]
                quoted = any(str(v)[:12] in f["explanation"] for v in row.dropna())
                clear[problem].append(bool(f["column"]) + quoted + bool(len(f["explanation"].split()) > 6))
    usd_row = sum(map(llm.cost_usd, recs)) / sum(1 for _ in recs) / 30
    return {"by_problem": {p: {"detection": found[p] / total[p], "found": found[p], "injected": total[p], "false_rows_per_100k": false_rows[p] / clean_rows * 1e5,
                               "false_batches": false_calls[p] / clean, "clarity": float(np.mean(clear[p])) if clear[p] else None} for p in PROBLEMS},
            "usd_per_million_rows": usd_row * 1e6, "rows_per_s": 30 / float(np.median([r["latency_s"] for r in recs])), "calls": len(recs), "clean_rows": clean_rows}


def judge_trials(n_batches: int = 3) -> dict:
    """The narrow yes/no judge on every distinct value of injected batches and of clean batches."""
    from common import llm
    from project_b.detect_llm import judge_pair, judge_text

    ask = {"complaint_descriptor_mismatch": lambda r: judge_pair(r.complaint_type, r.descriptor),
           "resolution_contradicts_status": lambda r: _pick_answer(judge_text(r.status, r.resolution_description), "contradiction"),
           "personal_data": lambda r: _pick_answer(judge_text(r.status, r.resolution_description), "personal")}
    cols = {"complaint_descriptor_mismatch": ["complaint_type", "descriptor"]}
    out = {}
    for problem, fn in ask.items():
        use, recs, kinds = cols.get(problem, ["status", "resolution_description"]), [], {}
        for i, b in enumerate(clean_batches()[:n_batches]):
            bad, truth = inject(b, problem, 0.01, rng_for(problem, i, 0.01))
            rows = bad.iloc[truth["rows"]]
            for r, k in zip(rows.itertuples(), truth.get("kind", ["all"] * len(rows))):
                p, rec = fn(r)
                recs.append(rec)
                f, t = kinds.get(str(k), (0, 0))
                kinds[str(k)] = (f + (p > 0.5), t + 1)
        flagged = n = values = wrong_values = 0
        for b in clean_batches()[:n_batches]:
            for _, count, r in ((k, len(g), g.iloc[0]) for k, g in b.dropna(subset=use).groupby(use)):
                p, rec = fn(r)
                recs.append(rec)
                n, flagged, values, wrong_values = n + count, flagged + count * (p > 0.5), values + 1, wrong_values + (p > 0.5)
        f, t = map(sum, zip(*kinds.values()))
        out[problem] = {"detection": f / t, "found": f, "injected": t, "by_kind": {k: a / c for k, (a, c) in kinds.items()}, "false_rows_per_100k": flagged / n * 1e5,
                        "clean_values": values, "clean_values_flagged": wrong_values, "usd_per_call": float(np.mean([llm.cost_usd(r) for r in recs])),
                        "p50_s": float(np.median([r["latency_s"] for r in recs]))}
    return out


def _pick_answer(result, name):
    answers, rec = result
    return answers[name], rec


def pipeline_trials(rules, stats, ask_llm=True, rate=0.01) -> dict:
    """End to end: 5 batches per problem through one pipeline, then all 20 clean batches."""
    from project_b.pipeline import Pipeline, flagged_rows

    pipe, out, rows = Pipeline(rules, stats, ask_llm), {}, 0
    t = time.perf_counter()
    for problem in PROBLEMS:
        found = total = 0
        for i, b in enumerate(clean_batches()[:5]):
            bad, truth = inject(b, problem, rate, rng_for(problem, i, rate))
            alerts = pipe.run(bad)
            rows += len(bad)
            if problem in BATCH_LEVEL:
                found, total = found + hit_batch([a for a in alerts if a.problem == problem], truth), total + 1
            else:
                found, total = found + np.isin(truth["rows"], flagged_rows(alerts, problem)).sum(), total + len(truth["rows"])
        out[problem] = {"detection": found / total, "found": int(found), "injected": int(total)}
    injected_calls, injected_usd = len(pipe.calls), pipe.usd
    fresh, false_rows, any_false, alarmed = Pipeline(rules, stats, ask_llm), {p: 0 for p in PROBLEMS}, 0, 0
    t0 = time.perf_counter()
    for b in clean_batches():
        alerts = fresh.run(b)
        alarmed += bool(alerts)
        for p in PROBLEMS:
            false_rows[p] += len(flagged_rows(alerts, p))
        hit = [a.rows for a in alerts if len(a.rows)]
        any_false += len(np.unique(np.concatenate(hit))) if hit else 0
    n = sum(map(len, clean_batches()))
    return {"by_problem": {p: out[p] | {"false_rows_per_100k": false_rows[p] / n * 1e5} for p in PROBLEMS}, "any_false_rows_per_100k": any_false / n * 1e5,
            "clean_batches_with_alert": alarmed / len(clean_batches()), "injected_rows": rows, "injected_calls": injected_calls, "injected_usd": injected_usd,
            "clean_rows": n, "clean_calls": len(fresh.calls), "clean_usd": fresh.usd, "skipped": len(pipe.skipped)}


def replay_half_year(rules, stats) -> dict:
    """The raw July-December feed, defects and all, month by month: what the pipeline costs and finds in real use."""
    from project_b.data import load
    from project_b.pipeline import Pipeline

    pipe, alerts, rows, spent = Pipeline(rules, stats), {}, 0, 0.0
    for m in range(7, 13):
        d = load(m, m)
        t = time.perf_counter()
        found = pipe.run(d)
        spent += time.perf_counter() - t
        rows += len(d)
        for a in found:
            alerts[a.problem] = alerts.get(a.problem, 0) + max(1, len(a.rows))
    return {"rows": rows, "flagged": alerts, "llm_calls": len(pipe.calls), "usd": pipe.usd, "seconds_incl_cache_reads": spent,
            "usd_per_million_rows": pipe.usd / rows * 1e6}


def pipeline_speed(rules, stats, frame) -> dict:
    """The whole pipeline without waiting for the LLM, best of 3, on one core: rows per second, and seconds for one batch."""
    from project_b.pipeline import Pipeline

    time_of = lambda x: min(_timed(Pipeline(rules, stats, ask_llm=False).run, x) for _ in range(3))
    return {"rows_per_s": len(frame) / time_of(frame), "batch_s": time_of(clean_batches()[0])}
