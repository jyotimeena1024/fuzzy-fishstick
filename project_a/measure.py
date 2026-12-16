"""Every number in RESULTS_A.md. Deterministic parts run live; LLM parts replay from llm_cache."""
import json
import statistics
import time
from collections import Counter

from common import llm
from project_a import compiler, engine, llm_query, parser, suite
from project_a.cases import YEARS, all_cases
from project_a.descriptions import DESCRIPTIONS

QUERY_MODEL, QUERY_CASES = llm.LITE, 60  # per year; 3.8 Flash's free quota (about 20 calls a day) is too small to measure
REPEAT_CASES = ("new-rebate-relief-722222", "hra-600000-400000-480000-metro", "mix-03", "surcharge-relief-10300000", "age-80")


def query_sample(n: int):
    """An even spread over the suite, so every group of edge cases is represented."""
    cases = all_cases()
    return [cases[round(i * (len(cases) - 1) / (n - 1))] for i in range(n)]


def latency_us(compute, fy) -> float:
    cases = [p for _, p in all_cases()]
    compute(cases[0], fy)
    runs = []
    for _ in range(5):
        t = time.perf_counter()
        for p in cases:
            compute(p, fy)
        runs.append((time.perf_counter() - t) / len(cases) * 1e6)
    return statistics.median(runs)


def deterministic(compute, fy) -> dict:
    r = suite.run(compute, fy)
    by_id = dict(all_cases())
    same = all(len({json.dumps(compute(by_id[c], fy), sort_keys=True) for _ in range(10)}) == 1 for c in REPEAT_CASES)
    return {"checked": r["checked"], "correct": r["checked"] - len(r["wrong"]) - 2 * len(r["errors"]), "loud": 2 * len(r["errors"]), "silent": len(r["wrong"]),
            "untraced": r["untraced"], "same_10_of_10": same, "latency_us": latency_us(compute, fy)}


def query(model: str, fy: str, n: int, thinking: str = "low") -> dict:
    other = YEARS[1 - YEARS.index(fy)]
    c, lat, cost, misses = Counter(), [], [], []
    for cid, p in query_sample(n):
        r = llm_query.compute(p, fy, model, thinking)
        lat.append(r["call"]["latency_s"])
        cost.append(llm.cost_usd(r["call"]))
        want, stale = suite.expected(cid, fy), suite.expected(cid, other)
        both = True
        for g in ("new", "old"):
            c["checked"] += 1
            if r["answer"] is None:
                c["loud"] += 1
                both = False
                continue
            a = r["answer"][g]
            c["traced"] += suite.traces(a)
            if a["total"] == want[g]:
                c["correct"] += 1
            else:
                both = False
                c["silent"] += 1
                c["within_1pct"] += abs(a["total"] - want[g]) <= 0.01 * max(want[g], 1)
                c["other_years_answer"] += a["total"] == stale[g] != want[g]
                misses.append((cid, g, a["total"], want[g]))
        c["both_right"] += both
    return {**c, "requests": n, "p50_s": statistics.median(lat), "p95_s": sorted(lat)[int(0.95 * (len(lat) - 1))], "usd_per_1000": 1000 * statistics.mean(cost), "misses": misses}


def query_repeats(model: str, cases=REPEAT_CASES, fy: str = "2024-25") -> dict:
    by_id, out = dict(all_cases()), {}
    for cid in cases:
        totals = [tuple(a[g]["total"] for g in ("new", "old")) if (a := llm_query.compute(by_id[cid], fy, model, sample=s)["answer"]) else None for s in range(1, 11)]
        want = tuple(suite.expected(cid, fy).values())
        out[cid] = {"distinct_answers": len(set(totals)), "correct": totals.count(want)}
    return out


def parse_all(model: str | None) -> dict:
    """model=None scores the regex baseline."""
    c, lat, cost, wrong = Counter(), [], [], []
    for did, text, gold in DESCRIPTIONS:
        if model:
            got, rec = parser.parse(text, model)
            lat.append(rec["latency_s"])
            cost.append(llm.cost_usd(rec))
        else:
            got = parser.parse_regex(text)
        s = parser.score(gold, got)
        c[s] += 1
        if s not in ("exact", "asked_right"):
            wrong.append((did, s, [t for t, _ in got.questions]))
    return {**c, "right": c["exact"] + c["asked_right"], "silent": c["wrong_silent"] + c["guessed_silent"], "wrong": wrong,
            "p50_s": statistics.median(lat) if lat else 0, "usd_per_1000": 1000 * statistics.mean(cost) if cost else 0}


def compile_trials(fy: str) -> list[dict]:
    """Each raw LLM compile, before any review, against the whole suite."""
    out = []
    for s in range(3):
        src, rec = compiler.compile_rules(fy, s)
        row = {"latency_s": rec["latency_s"], "usd": llm.cost_usd(rec)}
        try:
            fn = compiler.load_source(src)
            r = suite.run(lambda p, _: fn(p.to_dict()), fy)
            row |= {"checked": r["checked"], "silent": len(r["wrong"]), "loud": 2 * len(r["errors"]), "untraced": r["untraced"], "examples": r["wrong"][:3] + r["errors"][:2]}
        except Exception as e:
            row |= {"refused": f"{type(e).__name__}: {e}"}
        out.append(row)
    return out
