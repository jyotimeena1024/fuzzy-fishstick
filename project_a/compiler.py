"""Implementation C: an LLM turns the rule text into Python once. After review the file runs without an LLM.

    python -m project_a.compiler 2024-25      writes compiled/raw/fy2024_25_s0.py

A reviewed copy is saved by a person (or after the test gate) as compiled/fy2024_25.py. Only that copy is ever run in
production, and only after `check_source` has confirmed it cannot import, open files or reach dunder names.
"""
import ast
import re
import sys
from functools import lru_cache
from pathlib import Path

from common import llm
from project_a.llm_query import rule_text
from project_a.model import TaxInput

OUT = Path(__file__).parent / "compiled"
SAFE = {n: getattr(__import__("builtins"), n) for n in ("abs", "dict", "enumerate", "float", "int", "len", "list", "max", "min", "range", "reversed", "sorted", "str", "sum", "tuple", "zip")}

PROMPT = """Translate the tax rules below into one Python module for FY {fy}. Reply with Python code only.

Define exactly this entry point:

def compute(p: dict) -> dict:
    # returns {{"new": R, "old": R}} where R is
    # {{"taxable_income": int, "tax_lines": [{{"clause": str, "label": str, "amount": int}}], "total": int}}

p has these keys (whole rupees for the full year unless stated):
  age (int), gross_salary (includes HRA), basic_da, hra_received, rent_paid, metro (bool),
  sec_80c, nps_80ccd1b, health_self, family_senior (bool: anyone in the self/spouse/children group is 60 or older;
  treat it as true when age >= 60), health_parents, parents_senior (bool), home_loan_interest,
  loan_30k_limit (bool: the loan was for repairs or taken before 1 April 1999)

Requirements:
- No imports, no file or network access, no classes. Only plain functions and built-in min, max, sum, len, range, enumerate, int, abs.
- Use integer arithmetic for money. Never use round() or floats: to round n/d half up write (2*n + d) // (2*d).
- tax_lines lists every component of the tax: slab tax per slab, the rebate (negative), surcharge, marginal relief (negative), cess.
  Skip zero lines. "clause" is the exact rule heading, such as "NEW-87A". The amounts must add up to total exactly.
- Put the numbers from the rules in named constants at the top, each with a comment naming its rule heading.

<rules>
{rules}
</rules>"""


def check_source(source: str) -> None:
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, (ast.Import, ast.ImportFrom, ast.ClassDef, ast.Global, ast.While, ast.Try, ast.With)):
            raise ValueError(f"line {node.lineno}: {type(node).__name__} is not allowed in compiled rules")
        name = getattr(node, "attr", None) or getattr(node, "id", "")
        if isinstance(name, str) and name.startswith("__"):
            raise ValueError(f"line {node.lineno}: {name} is not allowed in compiled rules")


def load_source(source: str):
    check_source(source)
    scope = {"__builtins__": SAFE}
    exec(compile(source, "<compiled rules>", "exec"), scope)
    return scope["compute"]


# Hydrogen's free quota (20 calls a day) ran out before the second year, so that year used 3.6 Flash.
MODELS = {"2024-25": llm.STRONG, "2025-26": llm.FLASH36}


def compile_rules(fy: str, sample: int = 0) -> tuple[str, dict]:
    rec = llm.generate("a_compile", PROMPT.format(fy=fy, rules=rule_text(fy)), None, MODELS[fy], "high", sample)
    block = re.search(r"```(?:python)?\s*\n(.*?)```", rec["text"], re.S)
    return (block.group(1) if block else rec["text"]).strip() + "\n", rec


@lru_cache
def _reviewed(fy: str):
    path = OUT / f"fy{fy.replace('-', '_')}.py"
    if not path.exists():
        raise LookupError(f"no reviewed compiled rules for FY {fy}")
    return load_source(path.read_text(encoding="utf-8"))


def compute(p: TaxInput, fy: str) -> dict:
    return _reviewed(fy)(p.to_dict())


if __name__ == "__main__":
    fy = sys.argv[1]
    (OUT / "raw").mkdir(parents=True, exist_ok=True)
    for s in range(3):
        src, rec = compile_rules(fy, s)
        path = OUT / "raw" / f"fy{fy.replace('-', '_')}_s{s}.py"
        path.write_text(src, encoding="utf-8")
        print(path.name, f"{rec['latency_s']:.0f}s", rec["out_tokens"], "tokens")
