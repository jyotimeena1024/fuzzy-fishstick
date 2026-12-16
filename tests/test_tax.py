import copy

import pytest

from project_a import compiler, engine, suite
from project_a.cases import YEARS, all_cases
from project_a.descriptions import DESCRIPTIONS
from project_a.model import TaxInput
from project_a.parser import build, read_amounts

BUILT = [y for y in YEARS if (engine.RULES / f"fy{y.replace('-', '_')}.json").exists()]
COMPILED = [y for y in YEARS if (compiler.OUT / f"fy{y.replace('-', '_')}.py").exists()]


def test_suite_size_and_both_regimes():
    assert len(all_cases()) >= 200
    assert all(set(suite.OFFICIAL[c]) >= set(YEARS) for c, _ in all_cases())


@pytest.mark.parametrize("fy", BUILT)
def test_engine_matches_official_calculator(fy):
    r = suite.run(engine.compute, fy)
    assert not r["errors"] and not r["wrong"] and r["untraced"] == 0


@pytest.mark.parametrize("fy", COMPILED)
def test_compiled_rules_match_official_calculator(fy):
    r = suite.run(compiler.compute, fy)
    assert not r["errors"] and not r["wrong"] and r["untraced"] == 0


def test_hra_matches_official_hra_calculator():
    hra = engine.load_rules("2024-25")["hra"]
    checked = 0
    for cid, p in all_cases():
        if "official_hra_exemption" in suite.OFFICIAL[cid]:
            assert engine._hra_exemption(p, hra) == int(suite.OFFICIAL[cid]["official_hra_exemption"] + 0.5), cid
            checked += 1
    assert checked >= 40


def test_income_lines_add_up_to_taxable_income():
    for _, p in all_cases():
        for g in ("new", "old"):
            r = engine.compute(p, "2024-25")[g]
            assert sum(x["amount"] for x in r["income_lines"]) == r["taxable_income"]


def test_unknown_year_is_an_error_not_a_fallback():
    with pytest.raises(engine.UnknownYear):
        engine.compute(TaxInput(age=30, gross_salary=1), "2030-31")


def test_half_updated_rules_are_refused():
    cfg = copy.deepcopy(engine.load_rules("2024-25"))
    cfg["new"]["rebate"]["income_limit"] = 1_200_000  # limit raised, cap forgotten
    with pytest.raises(ValueError, match="rebate cap"):
        engine.check_rules(cfg, "2024-25")


@pytest.mark.parametrize("bad", [dict(age=-1, gross_salary=1), dict(age=30, gross_salary=1.5), dict(age=130, gross_salary=1),
                                 dict(age=30, gross_salary=100, basic_da=90, hra_received=20), dict(age=30, gross_salary=1, metro="yes")])
def test_bad_input_is_rejected(bad):
    with pytest.raises(ValueError):
        TaxInput(**bad)


def test_compiled_source_cannot_escape():
    for src in ("import os", "def compute(p):\n return ().__class__", "def compute(p):\n return open('x')"):
        with pytest.raises((ValueError, NameError)):
            compiler.load_source(src)({})


# --- parser, deterministic half ---
def fact(field, quote, amount=None, period="year", flag=None):
    return dict(field=field, quote=quote, amount=amount, period=period, flag=flag)


def test_read_amounts():
    assert read_amounts("Rs 18,50,000 or 1.5 lakh, dhai lakh, 25k, 80 hazaar, 1.2 crore") == [1850000, 150000, 250000, 25000, 80000, 12000000]


def test_number_not_in_the_message_becomes_a_question():
    text = "I am 30 and earn gross 12 lakh a year"
    facts = [fact("age", "30", 30), fact("gross_salary", "gross 12 lakh a year", 1_500_000)]
    assert build(facts, [], text).input is None
    facts[1] = fact("gross_salary", "gross 15 lakh a year", 1_500_000)  # invented quote
    assert build(facts, [], text).input is None
    facts[1] = fact("gross_salary", "gross 12 lakh a year", 1_200_000)
    assert build(facts, [], text).input == TaxInput(age=30, gross_salary=1_200_000)


def test_conflicting_figures_become_a_question():
    text = "age 30, gross 12 lakh a year, gross 15 lakh a year"
    r = build([fact("age", "age 30", 30), fact("gross_salary", "gross 12 lakh a year", 1_200_000), fact("gross_salary", "gross 15 lakh a year", 1_500_000)], [], text)
    assert r.input is None and r.questions[0][0] == "gross_salary"


def test_gold_descriptions_are_valid():
    for _, _, gold in DESCRIPTIONS:
        if isinstance(gold, dict):
            TaxInput(**gold)
