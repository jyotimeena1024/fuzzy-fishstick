"""Formatting helpers and tables used by templates/*.md. Reads results only; computes nothing new except ratios."""
PROBLEM = {"schema_change": "Missing or renamed column", "type_change": "Column type changes", "date_format_switch": "Date format switches", "lat_lon_swapped": "Latitude and longitude swapped",
           "exact_duplicate": "Exact duplicate", "near_duplicate": "Near duplicate", "null_spike": "Null spike for one agency", "closed_before_created": "Closed before created",
           "zip_borough_mismatch": "ZIP not in borough", "complaint_descriptor_mismatch": "Descriptor does not fit complaint", "resolution_contradicts_status": "Resolution contradicts status",
           "personal_data": "Personal data in free text"}


def n(x) -> str:
    return f"{x:,.0f}"


def pct(x, d=0) -> str:
    return f"{100 * x:.{d}f}%"


def usd(x) -> str:
    if x == 0:
        return "$0"
    return f"${x:,.0f}" if x >= 10 else f"${x:.2f}" if x >= 0.1 else f"${x:.2g}" if x >= 1e-4 else "under $0.0001"


def ratio(r, a="correct", b="checked") -> str:
    return f"{r[a]}/{r[b]} ({pct(r[a] / r[b], 0 if r[a] in (0, r[b]) else 1)})"


def table(head, rows) -> str:
    return "\n".join("| " + " | ".join(map(str, r)) + " |" for r in [head, ["---"] * len(head), *rows])


def detector_table(b) -> str:
    """One block of three numbers per detector family: detected, false alarms per 100,000 clean rows, cost per million rows."""
    rows = []
    for p, name in PROBLEM.items():
        ru, st, rv = b["detectors"]["rules"][p], b["detectors"]["stats"][p], b["review"]["by_problem"][p]
        cell = lambda r: f"{pct(r['detection'])} / {_false(r)}"
        judge = f"{pct(b['judge'][p]['detection'])} / {n(b['judge'][p]['false_rows_per_100k'])}" if p in b["judge"] else "not needed"
        rows.append([name, cell(ru), cell(st), cell(rv), judge])
    return table(["Problem", "Rules", "Statistics / ML", "LLM, general review", "LLM, narrow yes/no"], rows)


def _false(r) -> str:
    """Whole-batch alerts have no row count, so show the share of clean batches that raised one."""
    if r["false_rows_per_100k"] == 0 and r.get("false_batches"):
        return f"{pct(r['false_batches'])} of batches"
    return n(r["false_rows_per_100k"])


def speed_table(b) -> str:
    rows = []
    speed = lambda r: "over 100M" if r["rows_per_s"] > 1e8 else f"{r['rows_per_s'] / 1e6:.2f}M"
    c = lambda r: "no row alerts" if r["clarity"] is None else f"{r['clarity']:.1f}"
    for p, name in PROBLEM.items():
        ru, st, rv = b["detectors"]["rules"][p], b["detectors"]["stats"][p], b["review"]["by_problem"][p]
        rows.append([name, speed(ru), speed(st), usd(ru["usd_per_million_rows"]), usd(st["usd_per_million_rows"]), c(ru), c(st), c(rv)])
    return table(["Problem", "Rules rows/s", "Stats rows/s", "Rules $/M rows", "Stats $/M rows", "Clarity: rules", "Clarity: stats", "Clarity: LLM review"], rows)


def pipeline_table(b) -> str:
    rows = []
    for p, name in PROBLEM.items():
        w, o = b["pipeline"]["by_problem"][p], b["pipeline_no_llm"]["by_problem"][p]
        rows.append([name, pct(o["detection"], 1), pct(w["detection"], 1), f"{w['found']:,}/{w['injected']:,}", n(w["false_rows_per_100k"])])
    return table(["Problem", "Caught without LLM", "Caught by the hybrid", "Count", "False rows per 100,000"], rows)


def issues_table(b) -> str:
    esc = lambda s: s.replace("|", "\\|")
    return table(["Issue in the raw data", "Rows", "Share", "Example", "Where"], [[i["issue"], n(i["rows"]), pct(i["share"], 2 if i["share"] < 0.1 else 1), esc(i["example"]), esc(i["note"])] for i in b["issues"]])


def partial_table(a) -> str:
    return table(["Updated", "Forgotten", "Refused when loading", "Official-suite failures"], [[", ".join(x["updated"]), ", ".join(x["forgot"]), "yes" if x["refused_at_load"] else "**no**", x["suite_failures"]] for x in a["partial"]])


def compile_table(a) -> str:
    rows = []
    for fy, trials in a["compile_trials"].items():
        for i, t in enumerate(trials):
            got = t.get("refused") or f"{t['checked'] - t['silent'] - t['loud']}/{t['checked']}"
            rows.append([fy, i + 1, got, f"{t['latency_s']:.0f} s", usd(t["usd"])])
    return table(["Year", "Attempt", "Official totals matched, before any review", "Generation time", "Cost"], rows)


def repeat_table(a) -> str:
    return table(["Case", "Different answers in 10 runs", "Correct runs"], [[k, v["distinct_answers"], f"{v['correct']}/10"] for k, v in a["repeats"].items()])


def per_day(b, rows_per_day=50_000_000) -> dict:
    """Scale arithmetic for 50 million rows a day, from measured speed and cost."""
    speed, per_call = b["pipeline_speed"]["rows_per_s"], b["judge"]["resolution_contradicts_status"]["usd_per_call"]
    return {"avg_rows_s": rows_per_day / 86400, "core_hours": rows_per_day / speed / 3600, "llm_repetitive": b["replay"]["usd_per_million_rows"] * rows_per_day / 1e6,
            "llm_every_row": per_call * rows_per_day, "review_every_row": b["review"]["usd_per_million_rows"] * rows_per_day / 1e6,
            "calls_per_million": b["replay"]["llm_calls"] / b["replay"]["rows"] * 1e6, "llm_1pct_new": per_call * rows_per_day * 0.01}
