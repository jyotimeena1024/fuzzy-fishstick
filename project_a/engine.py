"""Implementation A: hand-coded rules.

The law's numbers live in rules/fy*.json, the law's shape lives here. Every line of the answer carries
the clause it comes from (ids match the headings in rule_text/), and the tax lines add up exactly to
the total, so each rupee can be traced.
"""
import json
from functools import lru_cache
from pathlib import Path

from project_a.model import TaxInput

RULES = Path(__file__).parent / "rules"
DEDUCTION_KEYS = {"80C", "80CCD(1B)", "80D", "80D_senior", "24(b)", "24(b)_repair_or_pre_1999"}


class UnknownYear(LookupError):
    """No rules for this year. Raised instead of falling back to another year's rules."""


def drop_paise(amount_x100: int) -> int:
    """The official calculator truncates tax, surcharge and cess to whole rupees. Integers only, no floats near money."""
    return amount_x100 // 100


def slab_tax_x100(income: int, slabs) -> int:
    """Exact tax x 100 (rates are whole percentages)."""
    total = 0
    for i, (start, rate) in enumerate(slabs):
        end = slabs[i + 1][0] if i + 1 < len(slabs) else income
        total += max(0, min(income, end) - start) * rate
    return total


def check_rules(cfg: dict, fy: str) -> None:
    """Catch a half-finished edit when the file loads, not in a user's answer."""
    def need(ok, msg):
        if not ok:
            raise ValueError(f"rules for {fy}: {msg}")

    need(cfg["fy"] == fy, f"file says {cfg['fy']}")
    need(set(cfg["caps"]) == DEDUCTION_KEYS, "caps list is incomplete")
    for regime in ("new", "old"):
        r = cfg[regime]
        for table in (*r["slabs"].values(), r["surcharge"]):
            need(table == sorted(table) and len({s for s, _ in table}) == len(table), f"{regime} table is not ascending")
            need([x for _, x in table] == sorted(x for _, x in table), f"{regime} rates are not rising")
        need(all(t[0] == [0, 0] for t in r["slabs"].values()), f"{regime} slabs must start with a nil slab")
        # Parliament sets the rebate cap so that nobody at the limit pays tax. A cap below that means
        # slabs, limit and cap were not all updated together.
        worst = max(slab_tax_x100(r["rebate"]["income_limit"], t) for t in r["slabs"].values())
        need(worst <= r["rebate"]["max"] * 100, f"{regime} rebate cap does not cover the tax at the rebate limit")


@lru_cache
def load_rules(fy: str) -> dict:
    path = RULES / f"fy{fy.replace('-', '_')}.json"
    if not path.exists():
        raise UnknownYear(f"no reviewed rules for FY {fy}")
    cfg = json.loads(path.read_text())
    check_rules(cfg, fy)
    return cfg


def _hra_exemption(p: TaxInput, hra: dict) -> int:
    if not p.rent_paid:
        return 0
    percent = hra["metro_percent"] if p.metro else hra["other_percent"]
    least_x100 = min(p.hra_received * 100, p.rent_paid * 100 - hra["rent_minus_percent"] * p.basic_da, percent * p.basic_da)
    return (max(0, least_x100) + 50) // 100  # nearest rupee; returns are filed in whole rupees


def _surcharge_rate(income: int, bands) -> int:
    return max((rate for start, rate in bands if income > start), default=0)


def compute_regime(p: TaxInput, cfg: dict, regime: str) -> dict:
    r, caps, R = cfg[regime], cfg["caps"], regime.upper()
    income_lines, tax_lines = [], []

    def line(target, clause, label, amount):
        if amount:
            target.append({"clause": clause, "label": label, "amount": amount})

    # --- income ---
    line(income_lines, "INPUT", "Gross salary", p.gross_salary)
    salary = p.gross_salary
    if r["allows_deductions"]:
        exempt = _hra_exemption(p, cfg["hra"])
        line(income_lines, f"{R}-10(13A)", "HRA exemption", -exempt)
        salary -= exempt
    std = min(r["standard_deduction"], salary)
    line(income_lines, f"{R}-16(ia)", "Standard deduction", -std)
    income = salary - std
    if r["allows_deductions"]:
        interest = min(p.home_loan_interest, caps["24(b)_repair_or_pre_1999" if p.loan_30k_limit else "24(b)"])
        senior_self = p.family_senior or p.age >= 60
        claims = [
            ("24(b)", "Home-loan interest, self-occupied house", interest),
            ("80C", "80C investments", min(p.sec_80c, caps["80C"])),
            ("80CCD(1B)", "Own NPS contribution", min(p.nps_80ccd1b, caps["80CCD(1B)"])),
            ("80D", "Health insurance, self and family", min(p.health_self, caps["80D_senior" if senior_self else "80D"])),
            ("80D", "Health insurance, parents", min(p.health_parents, caps["80D_senior" if p.parents_senior else "80D"])),
        ]
        for clause, label, amount in claims:
            used = min(amount, income)  # 80A(2): deductions stop at zero income
            line(income_lines, f"{R}-{clause}", label, -used)
            income -= used

    # --- tax before rebate, slab by slab (rounded cumulatively so the lines add up exactly) ---
    slabs = r["slabs"][max((k for k in r["slabs"] if p.age >= int(k)), key=int)]
    slab_clause = "NEW-115BAC(1A)" if regime == "new" else "OLD-SLABS"
    tax = 0
    for i, (start, rate) in enumerate(slabs):
        upto = min(income, slabs[i + 1][0]) if i + 1 < len(slabs) else income
        if upto > start:
            cumulative = drop_paise(slab_tax_x100(upto, slabs))
            line(tax_lines, slab_clause, f"{rate}% on {start:,} to {upto:,}", cumulative - tax)
            tax = cumulative
    before_rebate = tax

    # --- 87A rebate ---
    reb, over, rebate = r["rebate"], income - r["rebate"]["income_limit"], 0
    if over <= 0:
        rebate = min(tax, reb["max"])
    elif reb["marginal_relief"]:
        rebate = max(0, tax - over)
    line(tax_lines, f"{R}-87A", "Rebate" if over <= 0 else "Rebate (marginal relief)", -rebate)
    tax -= rebate

    # --- surcharge with marginal relief ---
    bands, rate = r["surcharge"], _surcharge_rate(income, r["surcharge"])
    surcharge_x100 = tax * rate
    line(tax_lines, f"{R}-SURCHARGE", f"Surcharge at {rate}%", drop_paise(surcharge_x100))
    if rate:
        threshold = max(start for start, _ in bands if income > start)
        tax_at_t = drop_paise(slab_tax_x100(threshold, slabs))
        ceiling_x100 = tax_at_t * (100 + _surcharge_rate(threshold, bands)) + (income - threshold) * 100
        capped_x100 = min(surcharge_x100, ceiling_x100 - tax * 100)
        line(tax_lines, "MARGINAL-RELIEF", f"Marginal relief above {threshold:,}", drop_paise(capped_x100) - drop_paise(surcharge_x100))
        surcharge_x100 = capped_x100
    surcharge = drop_paise(surcharge_x100)
    cess = (tax * 100 + surcharge_x100) * cfg["cess_percent"] // 10_000  # on the surcharge before its paise are dropped
    line(tax_lines, "CESS", f"Health and education cess {cfg['cess_percent']}%", cess)

    return {"taxable_income": income, "tax_before_rebate": before_rebate, "rebate": rebate, "surcharge": surcharge,
            "cess": cess, "total": tax + surcharge + cess, "income_lines": income_lines, "tax_lines": tax_lines}


def recommend(new_total: int, old_total: int) -> str:
    return "old" if old_total < new_total else "new"  # on a tie keep the default regime, 115BAC(1A)


def compute(p: TaxInput, fy: str) -> dict:
    cfg = load_rules(fy)
    new, old = (compute_regime(p, cfg, g) for g in ("new", "old"))
    return {"fy": fy, "new": new, "old": old, "recommended": recommend(new["total"], old["total"]),
            "saving": abs(new["total"] - old["total"])}
