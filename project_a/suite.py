"""Runs any implementation against the official calculator's answers."""
import json
from pathlib import Path

from project_a.cases import all_cases

OFFICIAL = json.loads((Path(__file__).parent / "data" / "official.json").read_text())


def expected(case_id: str, fy: str) -> dict:
    """{'new': total, 'old': total}. The official page shows paise on some surcharge totals; returns use whole rupees."""
    return {g: int(OFFICIAL[case_id][fy][g]["total"]) for g in ("new", "old")}


def traces(regime_answer: dict) -> bool:
    """Do the clause-tagged tax lines add up exactly to the total?"""
    lines = regime_answer["tax_lines"]
    return all(x.get("clause") for x in lines) and sum(x["amount"] for x in lines) == regime_answer["total"]


def run(compute, fy: str, cases=None) -> dict:
    """compute(TaxInput, fy) -> {'new': {...}, 'old': {...}}. Returns counts and the failing case ids."""
    wrong, errors, untraced, n = [], [], 0, 0
    for cid, p in cases or all_cases():
        want = expected(cid, fy)
        try:
            got = compute(p, fy)
        except Exception as e:  # a crash is a loud failure; a wrong number is a silent one
            n += 2
            errors.append((cid, f"{type(e).__name__}: {e}"))
            continue
        for g in ("new", "old"):
            n += 1
            untraced += not traces(got[g])
            if got[g]["total"] != want[g]:
                wrong.append((cid, g, got[g]["total"], want[g]))
    return {"checked": n, "wrong": wrong, "errors": errors, "untraced": untraced}
