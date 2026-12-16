NEW_STD_DEDUCTION = 75000  # NEW-16(ia)
NEW_SLABS = (  # NEW-115BAC(1A)
    (0, 300000, 0),
    (300000, 700000, 5),
    (700000, 1000000, 10),
    (1000000, 1200000, 15),
    (1200000, 1500000, 20),
    (1500000, None, 30),
)
NEW_87A_INCOME_LIMIT = 700000  # NEW-87A
NEW_87A_MAX_REBATE = 25000  # NEW-87A
NEW_SURCHARGE_BANDS = (  # NEW-SURCHARGE
    (0, 5000000, 0),
    (5000000, 10000000, 10),
    (10000000, 20000000, 15),
    (20000000, None, 25),
)

OLD_STD_DEDUCTION = 50000  # OLD-16(ia)
OLD_HRA_SALARY_PCT = 10  # OLD-10(13A)
OLD_HRA_METRO_PCT = 50  # OLD-10(13A)
OLD_HRA_NON_METRO_PCT = 40  # OLD-10(13A)
OLD_HOME_LOAN_LIMIT = 200000  # OLD-24(b)
OLD_HOME_LOAN_30K_LIMIT = 30000  # OLD-24(b)
OLD_80C_LIMIT = 150000  # OLD-80C
OLD_80CCD1B_LIMIT = 50000  # OLD-80CCD(1B)
OLD_80D_BASE_LIMIT = 25000  # OLD-80D
OLD_80D_SENIOR_LIMIT = 50000  # OLD-80D
OLD_SENIOR_AGE = 60  # OLD-80D, OLD-SLABS
OLD_SUPER_SENIOR_AGE = 80  # OLD-SLABS
OLD_SLABS_UNDER_60 = (  # OLD-SLABS
    (0, 250000, 0),
    (250000, 500000, 5),
    (500000, 1000000, 20),
    (1000000, None, 30),
)
OLD_SLABS_60_TO_79 = (  # OLD-SLABS
    (0, 300000, 0),
    (300000, 500000, 5),
    (500000, 1000000, 20),
    (1000000, None, 30),
)
OLD_SLABS_80_PLUS = (  # OLD-SLABS
    (0, 500000, 0),
    (500000, 1000000, 20),
    (1000000, None, 30),
)
OLD_87A_INCOME_LIMIT = 500000  # OLD-87A
OLD_87A_MAX_REBATE = 12500  # OLD-87A
OLD_SURCHARGE_BANDS = (  # OLD-SURCHARGE
    (0, 5000000, 0),
    (5000000, 10000000, 10),
    (10000000, 20000000, 15),
    (20000000, 50000000, 25),
    (50000000, None, 37),
)

CESS_PCT = 4  # CESS


def _round_half_up(n: int, d: int) -> int:
    return (2 * n + d) // (2 * d)


def _compute_hra_exemption(p: dict) -> int:
    rent_paid = max(0, p["rent_paid"])
    if rent_paid == 0:
        return 0
    hra_received = max(0, p["hra_received"])
    basic_da = max(0, p["basic_da"])
    pct = OLD_HRA_METRO_PCT if p["metro"] else OLD_HRA_NON_METRO_PCT
    a_scaled = hra_received * 100
    b_scaled = rent_paid * 100 - basic_da * OLD_HRA_SALARY_PCT
    c_scaled = basic_da * pct
    least_scaled = max(0, min(a_scaled, b_scaled, c_scaled))
    return _round_half_up(least_scaled, 100)


def _old_slabs_for_age(age: int) -> tuple:
    if age >= OLD_SUPER_SENIOR_AGE:
        return OLD_SLABS_80_PLUS
    if age >= OLD_SENIOR_AGE:
        return OLD_SLABS_60_TO_79
    return OLD_SLABS_UNDER_60


def _compute_slab_lines(taxable_income: int, slabs: tuple, clause: str) -> tuple:
    lines = []
    total_tax = 0
    for low, high, rate in slabs:
        if taxable_income <= low:
            break
        if high is None:
            taxable_in_slab = taxable_income - low
            label = f"Slab above {low} @ {rate}%"
        else:
            taxable_in_slab = min(taxable_income, high) - low
            label = f"Slab {low + 1} to {high} @ {rate}%"
        tax = (taxable_in_slab * rate) // 100
        total_tax += tax
        if tax != 0:
            lines.append({"clause": clause, "label": label, "amount": tax})
    return lines, total_tax


def _find_surcharge_band(taxable_income: int, bands: tuple) -> tuple:
    for low, high, rate in bands:
        if high is None or taxable_income <= high:
            return low, rate
    return 0, 0


def _compute_rebate_new(taxable_income: int, tax_before_rebate: int) -> int:
    if taxable_income <= NEW_87A_INCOME_LIMIT:
        return min(tax_before_rebate, NEW_87A_MAX_REBATE)
    excess = taxable_income - NEW_87A_INCOME_LIMIT
    if tax_before_rebate > excess:
        return tax_before_rebate - excess
    return 0


def _compute_rebate_old(taxable_income: int, tax_before_rebate: int) -> int:
    if taxable_income <= OLD_87A_INCOME_LIMIT:
        return min(tax_before_rebate, OLD_87A_MAX_REBATE)
    return 0


def _compute_tax_details(
    taxable_income: int,
    slabs: tuple,
    slab_clause: str,
    rebate_fn,
    rebate_clause: str,
    surcharge_bands: tuple,
    surcharge_clause: str,
) -> dict:
    lines, tax_before_rebate = _compute_slab_lines(taxable_income, slabs, slab_clause)
    rebate = rebate_fn(taxable_income, tax_before_rebate)
    if rebate != 0:
        lines.append({"clause": rebate_clause, "label": "Rebate u/s 87A", "amount": -rebate})

    tax_after_rebate = tax_before_rebate - rebate

    threshold, s_rate = _find_surcharge_band(taxable_income, surcharge_bands)
    surcharge_paise = tax_after_rebate * s_rate
    surcharge_shown = surcharge_paise // 100
    if surcharge_shown != 0:
        lines.append(
            {"clause": surcharge_clause, "label": f"Surcharge @ {s_rate}%", "amount": surcharge_shown}
        )

    surcharge_after_relief_paise = surcharge_paise
    marginal_relief_shown = 0
    if s_rate > 0:
        _, tax_at_t = _compute_slab_lines(threshold, slabs, slab_clause)
        rebate_at_t = rebate_fn(threshold, tax_at_t)
        tax_after_rebate_at_t = tax_at_t - rebate_at_t
        _, rate_at_t = _find_surcharge_band(threshold, surcharge_bands)
        surcharge_at_t_paise = tax_after_rebate_at_t * rate_at_t
        cap_paise = (
            tax_after_rebate_at_t * 100
            + surcharge_at_t_paise
            + (taxable_income - threshold) * 100
        )
        total_before_relief_paise = tax_after_rebate * 100 + surcharge_paise
        if total_before_relief_paise > cap_paise:
            relief_paise = total_before_relief_paise - cap_paise
            surcharge_after_relief_paise = surcharge_paise - relief_paise
            marginal_relief_shown = relief_paise // 100
            if marginal_relief_shown != 0:
                lines.append(
                    {
                        "clause": "MARGINAL-RELIEF",
                        "label": "Marginal relief",
                        "amount": -marginal_relief_shown,
                    }
                )

    tax_plus_surcharge_paise = tax_after_rebate * 100 + surcharge_after_relief_paise
    cess = (CESS_PCT * tax_plus_surcharge_paise) // 10000
    if cess != 0:
        lines.append(
            {
                "clause": "CESS",
                "label": f"Health and education cess @ {CESS_PCT}%",
                "amount": cess,
            }
        )

    total = tax_after_rebate + surcharge_shown - marginal_relief_shown + cess
    return {"taxable_income": taxable_income, "tax_lines": lines, "total": total}


def _compute_new(p: dict) -> dict:
    gross_salary = max(0, p["gross_salary"])
    std_deduction = min(NEW_STD_DEDUCTION, gross_salary)
    taxable_income = gross_salary - std_deduction
    return _compute_tax_details(
        taxable_income,
        NEW_SLABS,
        "NEW-115BAC(1A)",
        _compute_rebate_new,
        "NEW-87A",
        NEW_SURCHARGE_BANDS,
        "NEW-SURCHARGE",
    )


def _compute_old(p: dict) -> dict:
    gross_salary = max(0, p["gross_salary"])
    hra_exemption = _compute_hra_exemption(p)
    salary_after_hra = max(0, gross_salary - hra_exemption)
    std_deduction = min(OLD_STD_DEDUCTION, salary_after_hra)
    income_from_salary = salary_after_hra - std_deduction

    hp_limit = OLD_HOME_LOAN_30K_LIMIT if p["loan_30k_limit"] else OLD_HOME_LOAN_LIMIT
    hp_interest = min(max(0, p["home_loan_interest"]), hp_limit)
    gross_total_income = max(0, income_from_salary - hp_interest)

    d_80c = min(max(0, p["sec_80c"]), OLD_80C_LIMIT)
    d_80ccd1b = min(max(0, p["nps_80ccd1b"]), OLD_80CCD1B_LIMIT)

    self_senior = p["family_senior"] or (p["age"] >= OLD_SENIOR_AGE)
    self_limit = OLD_80D_SENIOR_LIMIT if self_senior else OLD_80D_BASE_LIMIT
    d_80d_self = min(max(0, p["health_self"]), self_limit)

    parents_limit = OLD_80D_SENIOR_LIMIT if p["parents_senior"] else OLD_80D_BASE_LIMIT
    d_80d_parents = min(max(0, p["health_parents"]), parents_limit)

    total_chap6a = d_80c + d_80ccd1b + d_80d_self + d_80d_parents
    taxable_income = max(0, gross_total_income - total_chap6a)

    slabs = _old_slabs_for_age(p["age"])
    return _compute_tax_details(
        taxable_income,
        slabs,
        "OLD-SLABS",
        _compute_rebate_old,
        "OLD-87A",
        OLD_SURCHARGE_BANDS,
        "OLD-SURCHARGE",
    )


def compute(p: dict) -> dict:
    return {"new": _compute_new(p), "old": _compute_old(p)}
