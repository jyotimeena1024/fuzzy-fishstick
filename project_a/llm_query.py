"""Implementation B: the LLM reads the rule text on every request and does the arithmetic itself."""
import json
from pathlib import Path

from common import llm
from project_a.model import TaxInput

TEXT = Path(__file__).parent / "rule_text"
_REGIME = {
    "type": "object",
    "properties": {
        "taxable_income": {"type": "integer"},
        "tax_lines": {"type": "array", "items": {
            "type": "object",
            "properties": {"clause": {"type": "string"}, "label": {"type": "string"}, "amount": {"type": "integer"}},
            "required": ["clause", "label", "amount"]}},
        "total": {"type": "integer"},
    },
    "required": ["taxable_income", "tax_lines", "total"],
}
SCHEMA = {"type": "object", "properties": {"new": _REGIME, "old": _REGIME}, "required": ["new", "old"]}


def rule_text(fy: str) -> str:
    return (TEXT / f"fy{fy.replace('-', '_')}.md").read_text(encoding="utf-8")


def prompt_for(p: TaxInput, fy: str) -> str:
    return f"""Compute this salaried resident's income tax for FY {fy} under both regimes, using only the rules below.
All amounts are rupees for the full year. gross_salary includes HRA. Work step by step before answering.
tax_lines must list every component of the final tax (slab tax per slab, rebate as a negative number, surcharge,
marginal relief as a negative number, cess), each with the rule heading it comes from, and must add up to total.

<rules>
{rule_text(fy)}
</rules>

<taxpayer>
{json.dumps(p.to_dict())}
</taxpayer>"""


def compute(p: TaxInput, fy: str, model: str = llm.FLASH, thinking: str = "low", sample: int = 0, purpose: str = "a_query") -> dict:
    rec = llm.generate(purpose, prompt_for(p, fy), SCHEMA, model, thinking, sample)
    try:
        answer = json.loads(rec["text"])
    except json.JSONDecodeError:
        answer = None  # a visible failure, counted separately from a silently wrong number
    return {"answer": answer, "call": rec}
