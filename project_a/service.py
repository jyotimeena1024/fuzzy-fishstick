"""The shipped design: LLM reads the message, rules decide and compute.

    python -m project_a.service "I'm 29, gross salary 12 lakh a year"          (add --year 2024-25 for last year)
"""
import argparse

from project_a import engine
from project_a.parser import parse


def answer(text: str, fy: str) -> str:
    parsed, _ = parse(text)
    if parsed.input is None:
        return "I need a little more before I can calculate this:\n" + "\n".join(f"  - {q}" for _, q in parsed.questions)
    r = engine.compute(parsed.input, fy)
    better, other = r["recommended"], "old" if r["recommended"] == "new" else "new"
    out = [f"FY {fy}: choose the {better} regime. Tax Rs {r[better]['total']:,}, against Rs {r[other]['total']:,} in the {other} regime (Rs {r['saving']:,} less)."]
    for g in (better, other):
        out.append(f"\n{g.upper()} REGIME")
        for x in r[g]["income_lines"]:
            out.append(f"  {x['amount']:>14,}  {x['label']}  [{x['clause']}]")
        out.append(f"  {r[g]['taxable_income']:>14,}  = taxable income")
        for x in r[g]["tax_lines"]:
            out.append(f"  {x['amount']:>14,}  {x['label']}  [{x['clause']}]")
        out.append(f"  {r[g]['total']:>14,}  = tax payable")
    return "\n".join(out + [""] + [f"Note: {n}" for n in parsed.notes])


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("text")
    ap.add_argument("--year", default="2025-26")
    a = ap.parse_args()
    print(answer(a.text, a.year))
