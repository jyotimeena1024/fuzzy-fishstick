"""Test inputs for Project A. Expected tax is NOT computed here: it comes from the Income Tax
Department's calculators (data/official.json), so no implementation marks its own homework.

Each case says what the official calculator must be fed. The e-filing calculator rejects amounts
above a statutory cap instead of capping them, so the capped amounts are written out here by hand
for the cap cases and by `_capped` for the rest.
"""
import random

from project_a.model import TaxInput

YEARS = ("2024-25", "2025-26")
LAKH, CRORE = 100_000, 10_000_000


def _inputs():
    out = []

    def add(tag, **kw):
        out.append((tag, TaxInput(**kw)))

    # 1. New-regime thresholds of BOTH years (a threshold that moved is where stale rules hide).
    for t in (3, 4, 7, 8, 10, 12, 15, 16, 20, 24, 50, 100, 200, 500):
        for d in (-1, 0, 1):
            add(f"new-threshold-{t}L{d:+d}", age=35, gross_salary=t * LAKH + 75_000 + d)
    # 2. New-regime rebate marginal relief: inside, at the end of, and just past the band.
    for ti in (700_100, 715_000, 722_222, 722_223, 725_000, 1_200_010, 1_225_000, 1_270_588, 1_270_589, 1_280_000):
        add(f"new-rebate-relief-{ti}", age=35, gross_salary=ti + 75_000)
    # 3. Old-regime thresholds for each age band.
    for age in (45, 65, 82):
        for t in (250_000, 300_000, 500_000, 1_000_000):
            for d in (-1, 0, 1):
                add(f"old-threshold-{t}{d:+d}-age{age}", age=age, gross_salary=t + 50_000 + d)
        for t in (50, 100, 200, 500):
            add(f"old-surcharge-{t}L+1-age{age}", age=age, gross_salary=t * LAKH + 50_000 + 1)
    for t in (50, 100, 200, 500):
        for d in (-1, 0):
            add(f"old-surcharge-{t}L{d:+d}", age=45, gross_salary=t * LAKH + 50_000 + d)
    # 4. Surcharge marginal relief: inside the band and beyond it.
    for ti in (5_050_000, 5_195_000, 5_200_000, 10_100_000, 10_300_000, 20_500_000, 21_500_000, 50_500_000, 54_000_000, 60_000_000):
        add(f"surcharge-relief-{ti}", age=40, gross_salary=ti + 50_000)
    # 5. Age boundaries.
    for age in (18, 59, 60, 61, 79, 80, 81):
        add(f"age-{age}", age=age, gross_salary=900_000)
    # 6. Tiny salaries: standard deduction cannot exceed salary.
    for g in (0, 1, 49_999, 50_000, 50_001, 74_999, 75_000, 75_001):
        add(f"tiny-{g}", age=30, gross_salary=g)
    # 7. Deduction caps, one rupee either side.
    for v in (149_999, 150_000, 150_001, 400_000):
        add(f"80C-{v}", age=30, gross_salary=1_500_000, sec_80c=v)
    for v in (49_999, 50_000, 50_001, 120_000):
        add(f"80CCD1B-{v}", age=30, gross_salary=1_500_000, nps_80ccd1b=v)
    for v in (24_999, 25_000, 25_001, 49_999, 50_000, 50_001):
        add(f"80D-self-{v}", age=30, gross_salary=1_500_000, health_self=v)
        add(f"80D-self-senior-{v}", age=62, gross_salary=1_500_000, health_self=v)
        add(f"80D-spouse-senior-{v}", age=58, gross_salary=1_500_000, health_self=v, family_senior=True)
        add(f"80D-parents-{v}", age=30, gross_salary=1_500_000, health_parents=v)
        add(f"80D-parents-senior-{v}", age=30, gross_salary=1_500_000, health_parents=v, parents_senior=True)
    add("80D-max-both-senior", age=64, gross_salary=2_000_000, health_self=70_000, health_parents=90_000, parents_senior=True)
    for v in (199_999, 200_000, 200_001, 500_000):
        add(f"24b-{v}", age=35, gross_salary=1_800_000, home_loan_interest=v)
    for v in (29_999, 30_000, 30_001, 200_000):
        add(f"24b-30k-{v}", age=35, gross_salary=1_800_000, home_loan_interest=v, loan_30k_limit=True)
    # 8. Deductions larger than income.
    add("deductions-exceed-income", age=30, gross_salary=300_000, sec_80c=150_000, nps_80ccd1b=50_000, health_self=25_000, home_loan_interest=200_000)
    add("loss-exceeds-salary", age=30, gross_salary=180_000, home_loan_interest=200_000)
    # 9. Deductions that land income exactly on the old-regime rebate limit.
    for d in (-1, 0, 1, 500):
        add(f"old-rebate-via-80C{d:+d}", age=40, gross_salary=700_000 + d, sec_80c=150_000)
    # 10. HRA: each of the three limbs binding, metro / non-metro, rent at or below 10% of basic.
    for basic, hra, rent, metro in (
        (600_000, 240_000, 180_000, True), (600_000, 240_000, 180_000, False),
        (600_000, 100_000, 300_000, True), (600_000, 100_000, 300_000, False),
        (600_000, 400_000, 480_000, True), (600_000, 400_000, 480_000, False),
        (600_000, 240_000, 60_000, True), (600_000, 240_000, 60_001, True), (600_000, 240_000, 59_999, False),
        (600_000, 240_000, 0, True), (600_000, 300_000, 360_000, True), (600_000, 240_000, 300_000, False),
        (1_500_000, 750_000, 1_200_000, True), (1_500_000, 750_000, 1_200_000, False),
        (333_335, 150_000, 200_000, True), (333_333, 150_000, 200_000, False),
    ):
        add(f"hra-{basic}-{hra}-{rent}-{'metro' if metro else 'other'}", age=33, gross_salary=basic + hra + 200_000,
            basic_da=basic, hra_received=hra, rent_paid=rent, metro=metro)
    # 11. Realistic mixtures, fixed seed.
    rng = random.Random(20261021)
    for i in range(45):
        gross = rng.choice((rng.randrange(400_000, 2_500_000), rng.randrange(2_500_000, 70_000_000)))
        basic = gross * rng.choice((40, 45, 50)) // 100
        hra = basic * rng.choice((0, 30, 40, 50)) // 100
        add(f"mix-{i:02d}", age=rng.choice((24, 31, 42, 57, 60, 68, 79, 80, 86)), gross_salary=gross, basic_da=basic,
            hra_received=hra, rent_paid=rng.randrange(0, basic) if hra else 0, metro=rng.random() < 0.5,
            sec_80c=rng.randrange(0, 250_000), nps_80ccd1b=rng.choice((0, 30_000, 50_000, 80_000)),
            health_self=rng.randrange(0, 60_000), health_parents=rng.randrange(0, 60_000),
            parents_senior=rng.random() < 0.5, home_loan_interest=rng.choice((0, 0, 120_000, 260_000)))
    return out


def all_cases():
    """[(case_id, TaxInput)], ids unique."""
    cases = _inputs()
    ids = [c[0] for c in cases]
    assert len(set(ids)) == len(ids), "duplicate case id"
    return cases


def official_request(p: TaxInput):
    """What to type into the e-filing calculator's old-regime form (HRA exemption is subtracted later)."""
    self_cap = 50_000 if (p.family_senior or p.age >= 60) else 25_000
    d80 = min(p.health_self, self_cap) + min(p.health_parents, 50_000 if p.parents_senior else 25_000)
    return {
        "hp": min(p.home_loan_interest, 30_000 if p.loan_30k_limit else 200_000),
        "c80": min(p.sec_80c, 150_000), "ccd": min(p.nps_80ccd1b, 50_000), "d80": d80,
        "band": 0 if p.age < 60 else 1 if p.age < 80 else 2,
    }


if __name__ == "__main__":
    print(len(all_cases()), "cases x 2 regimes x 2 years")
