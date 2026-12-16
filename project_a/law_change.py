"""Task 5: what happens to each implementation when FY 2024-25 becomes FY 2025-26."""
import copy
import itertools
import json
import random

from project_a import compiler, engine, suite
from project_a.cases import all_cases
from project_a.model import TaxInput

OLD, NEW = "2024-25", "2025-26"


def stale_rules() -> dict:
    """Nobody updates anything: last year's rules answer this year's questions. Every miss is silent."""
    r = suite.run(lambda p, _: engine.compute(p, OLD), NEW)
    return {"checked": r["checked"], "silently_wrong": len(r["wrong"]), "loud": len(r["errors"])}


def partial_updates() -> list[dict]:
    """Someone updates some of the three new-regime numbers and forgets the rest. Who notices?"""
    old, new = engine.load_rules(OLD), engine.load_rules(NEW)
    edits = {"slabs": lambda c: c["new"].update(slabs=new["new"]["slabs"]),
             "rebate limit": lambda c: c["new"]["rebate"].update(income_limit=new["new"]["rebate"]["income_limit"]),
             "rebate cap": lambda c: c["new"]["rebate"].update(max=new["new"]["rebate"]["max"])}
    out = []
    for k in range(1, len(edits)):
        for done in itertools.combinations(edits, k):
            cfg = copy.deepcopy(old) | {"fy": NEW}
            for name in done:
                edits[name](cfg)
            try:
                engine.check_rules(cfg, NEW)
                caught = False
            except ValueError:
                caught = True
            wrong = suite.run(lambda p, _: {g: engine.compute_regime(p, cfg, g) for g in ("new", "old")}, NEW)["wrong"]
            out.append({"updated": list(done), "forgot": [e for e in edits if e not in done], "refused_at_load": caught, "suite_failures": len(wrong)})
    return out


def cross_check(fy: str, n: int = 20_000) -> int:
    """Disagreements between hand-coded and compiled rules on random people. Needs no official answers,
    so it also works in the days after a Budget, before the Department's calculator is updated."""
    rng, bad = random.Random(5), 0
    for _ in range(n):
        gross = rng.randrange(0, rng.choice((1_500_000, 6_000_000, 70_000_000)))
        basic = rng.randrange(0, gross // 2 + 1)
        p = TaxInput(age=rng.randrange(18, 95), gross_salary=gross, basic_da=basic, hra_received=rng.randrange(0, basic + 1), rent_paid=rng.randrange(0, basic + 1), metro=rng.random() < .5,
                     sec_80c=rng.randrange(0, 300_000), nps_80ccd1b=rng.randrange(0, 90_000), health_self=rng.randrange(0, 80_000), family_senior=rng.random() < .3,
                     health_parents=rng.randrange(0, 80_000), parents_senior=rng.random() < .5, home_loan_interest=rng.randrange(0, 400_000), loan_30k_limit=rng.random() < .1)
        a, c = engine.compute(p, fy), compiler.compute(p, fy)
        bad += any(a[g]["total"] != c[g]["total"] or a[g]["taxable_income"] != c[g]["taxable_income"] for g in ("new", "old"))
    return bad


def recorded_times() -> dict:
    """Wall-clock times noted while making the change. These are records, not something a re-run can reproduce."""
    return json.loads((suite.Path(__file__).parent / "data" / "change_log.json").read_text())
