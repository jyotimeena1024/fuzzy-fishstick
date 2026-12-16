"""One command for every reported number: run the tests, measure both projects, write results.json, fill in the reports.

    python run_all.py            (about 5 minutes; no API key needed, LLM answers replay from llm_cache/)
    python run_all.py --render   (only rebuild the reports from results.json)

The reports are templates/*.md with {{ python expressions }} over results.json, so no number is typed by hand.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parent
CPU_USD_PER_HOUR = 0.05  # assumption: list price of one cloud vCPU. Rule costs scale linearly with it.


def cpu_usd(seconds: float) -> float:
    return seconds * CPU_USD_PER_HOUR / 3600


def project_a() -> dict:
    from common import llm
    from project_a import compiler, engine, law_change, measure, suite
    from project_a.cases import YEARS, all_cases

    out = {"cases": len(all_cases()), "hra_checked": sum("official_hra_exemption" in r for r in suite.OFFICIAL.values()), "engine": {}, "compiled": {}, "query": {}, "compile_trials": {}, "cross_check": {}}
    for fy in YEARS:
        out["engine"][fy] = measure.deterministic(engine.compute, fy)
        out["compiled"][fy] = measure.deterministic(compiler.compute, fy)
        out["query"][fy] = measure.query(measure.QUERY_MODEL, fy, measure.QUERY_CASES)
        out["compile_trials"][fy] = measure.compile_trials(fy)
        out["cross_check"][fy] = law_change.cross_check(fy)
    for part in ("engine", "compiled"):
        for r in out[part].values():
            r["usd_per_1000"] = cpu_usd(r["latency_us"] / 1e6 * 1000)
    out["query_high"] = measure.query(measure.QUERY_MODEL, YEARS[0], 20, "high")
    out["query_low_same_20"] = measure.query(measure.QUERY_MODEL, YEARS[0], 20)
    out["repeats"] = measure.query_repeats(measure.QUERY_MODEL)
    out["parser"] = measure.parse_all(llm.LITE)
    out["regex_parser"] = measure.parse_all(None)
    out["stale"] = law_change.stale_rules()
    out["partial"] = law_change.partial_updates()
    out["times"] = law_change.recorded_times()
    return out


def project_b() -> dict:
    from project_b import evaluate, profile
    from project_b.data import load, reference
    from project_b.detect_rules import Rules
    from project_b.detect_stats import Stats

    rows, issues = profile.issues()
    ref = reference()
    rules, stats = Rules(ref), Stats(ref)
    frame = load(7, 7).head(100_000)
    detectors = evaluate.all_deterministic(rules, stats, frame)
    for per_problem in detectors.values():
        for r in per_problem.values():
            r["usd_per_million_rows"] = cpu_usd(1e6 / r["rows_per_s"])
    replay = evaluate.replay_half_year(rules, stats)
    return {"rows": rows, "issues": issues, "cardinality": profile.cardinality(), "detectors": detectors,
            "review": evaluate.review_trials(), "judge": evaluate.judge_trials(), "pipeline": evaluate.pipeline_trials(rules, stats),
            "pipeline_no_llm": evaluate.pipeline_trials(rules, stats, ask_llm=False), "pipeline_speed": evaluate.pipeline_speed(rules, stats, frame), "replay": replay}


def render(r: dict) -> None:
    import report

    scope = {"R": r, "A": r["a"], "B": r["b"], **{k: v for k, v in vars(report).items() if not k.startswith("_")}}
    for t in sorted((ROOT / "templates").glob("*.md")):
        text = re.sub(r"\{\{(.+?)\}\}", lambda m: str(eval(m.group(1), scope)), t.read_text(encoding="utf-8"), flags=re.S)
        (ROOT / t.name).write_text(text, encoding="utf-8", newline="\n")
        print("wrote", t.name)


if __name__ == "__main__":
    path = ROOT / "results.json"
    if "--render" not in sys.argv:
        subprocess.run([sys.executable, "-m", "pytest", "-q"], cwd=ROOT, check=True)
        print("measuring Project A", flush=True)
        a = project_a()
        print("measuring Project B", flush=True)
        path.write_text(json.dumps({"cpu_usd_per_hour": CPU_USD_PER_HOUR, "a": a, "b": project_b()}, indent=1, ensure_ascii=False, default=float) + "\n", encoding="utf-8")
    render(json.loads(path.read_text(encoding="utf-8")))
