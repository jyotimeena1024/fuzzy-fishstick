# Constants from FY 2024-25 (AY 2025-26) salary-tax rules

PERCENT_BASE = 100  # ROUNDING

# NEW REGIME
NEW_STD_DEDUCTION = 75_000  # NEW-16(ia)

NEW_SLAB_LIMIT_0 = 3_00_000  # NEW-115BAC(1A)
NEW_SLAB_LIMIT_1 = 7_00_000  # NEW-115BAC(1A)
NEW_SLAB_LIMIT_2 = 10_00_000  # NEW-115BAC(1A)
NEW_SLAB_LIMIT_3 = 12_00_000  # NEW-115BAC(1A)
NEW_SLAB_LIMIT_4 = 15_00_000  # NEW-115BAC(1A)

NEW_SLAB_RATE_0 = 0  # NEW-115BAC(1A)
NEW_SLAB_RATE_1 = 5  # NEW-115BAC(1A)
NEW_SLAB_RATE_2 = 10  # NEW-115BAC(1A)
NEW_SLAB_RATE_3 = 15  # NEW-115BAC(1A)
NEW_SLAB_RATE_4 = 20  # NEW-115BAC(1A)
NEW_SLAB_RATE_5 = 30  # NEW-115BAC(1A)

NEW_87A_INCOME_LIMIT = 7_00_000  # NEW-87A
NEW_87A_MAX_REBATE = 25_000  # NEW-87A

NEW_SURCHARGE_THRESHOLD_1 = 50_00_000  # NEW-SURCHARGE
NEW_SURCHARGE_THRESHOLD_2 = 1_00_00_000  # NEW-SURCHARGE
NEW_SURCHARGE_THRESHOLD_3 = 2_00_00_000  # NEW-SURCHARGE

NEW_SURCHARGE_RATE_0 = 0  # NEW-SURCHARGE
NEW_SURCHARGE_RATE_1 = 10  # NEW-SURCHARGE
NEW_SURCHARGE_RATE_2 = 15  # NEW-SURCHARGE
NEW_SURCHARGE_RATE_3 = 25  # NEW-SURCHARGE

# OLD REGIME
OLD_STD_DEDUCTION = 50_000  # OLD-16(ia)

OLD_HRA_RENT_PCT = 10  # OLD-10(13A)
OLD_HRA_METRO_PCT = 50  # OLD-10(13A)
OLD_HRA_NON_METRO_PCT = 40  # OLD-10(13A)

OLD_24B_LIMIT_200K = 2_00_000  # OLD-24(b)
OLD_24B_LIMIT_30K = 30_000  # OLD-24(b)

OLD_80C_LIMIT = 1_50_000  # OLD-80C
OLD_80CCD1B_LIMIT = 50_000  # OLD-80CCD(1B)

OLD_80D_NORMAL_LIMIT = 25_000  # OLD-80D
OLD_80D_SENIOR_LIMIT = 50_000  # OLD-80D
OLD_80D_SENIOR_AGE = 60  # OLD-80D

OLD_AGE_SENIOR = 60  # OLD-SLABS
OLD_AGE_SUPER_SENIOR = 80  # OLD-SLABS

OLD_SLAB_LIMIT_NORMAL_0 = 2_50_000  # OLD-SLABS
OLD_SLAB_LIMIT_SENIOR_0 = 3_00_000  # OLD-SLABS
OLD_SLAB_LIMIT_SUPER_0 = 5_00_000  # OLD-SLABS
OLD_SLAB_LIMIT_1 = 5_00_000  # OLD-SLABS
OLD_SLAB_LIMIT_2 = 10_00_000  # OLD-SLABS

OLD_SLAB_RATE_0 = 0  # OLD-SLABS
OLD_SLAB_RATE_1 = 5  # OLD-SLABS
OLD_SLAB_RATE_2 = 20  # OLD-SLABS
OLD_SLAB_RATE_3 = 30  # OLD-SLABS

OLD_87A_INCOME_LIMIT = 5_00_000  # OLD-87A
OLD_87A_MAX_REBATE = 12_500  # OLD-87A

OLD_SURCHARGE_THRESHOLD_1 = 50_00_000  # OLD-SURCHARGE
OLD_SURCHARGE_THRESHOLD_2 = 1_00_00_000  # OLD-SURCHARGE
OLD_SURCHARGE_THRESHOLD_3 = 2_00_00_000  # OLD-SURCHARGE
OLD_SURCHARGE_THRESHOLD_4 = 5_00_00_000  # OLD-SURCHARGE

OLD_SURCHARGE_RATE_0 = 0  # OLD-SURCHARGE
OLD_SURCHARGE_RATE_1 = 10  # OLD-SURCHARGE
OLD_SURCHARGE_RATE_2 = 15  # OLD-SURCHARGE
OLD_SURCHARGE_RATE_3 = 25  # OLD-SURCHARGE
OLD_SURCHARGE_RATE_4 = 37  # OLD-SURCHARGE

# BOTH REGIMES
CESS_RATE = 4  # CESS


def _new_slabs():
    return (
        (0, NEW_SLAB_LIMIT_0, NEW_SLAB_RATE_0, "Slab up to 3,00,000 @ 0%"),
        (NEW_SLAB_LIMIT_0, NEW_SLAB_LIMIT_1, NEW_SLAB_RATE_1, "Slab 3,00,001 to 7,00,000 @ 5%"),
        (NEW_SLAB_LIMIT_1, NEW_SLAB_LIMIT_2, NEW_SLAB_RATE_2, "Slab 7,00,001 to 10,00,000 @ 10%"),
        (NEW_SLAB_LIMIT_2, NEW_SLAB_LIMIT_3, NEW_SLAB_RATE_3, "Slab 10,00,001 to 12,00,000 @ 15%"),
        (NEW_SLAB_LIMIT_3, NEW_SLAB_LIMIT_4, NEW_SLAB_RATE_4, "Slab 12,00,001 to 15,00,000 @ 20%"),
        (NEW_SLAB_LIMIT_4, -1, NEW_SLAB_RATE_5, "Slab above 15,00,000 @ 30%"),
    )


def _old_slabs(age):
    if age >= OLD_AGE_SUPER_SENIOR:
        return (
            (0, OLD_SLAB_LIMIT_SUPER_0, OLD_SLAB_RATE_0, "Slab up to 5,00,000 @ 0%"),
            (OLD_SLAB_LIMIT_SUPER_0, OLD_SLAB_LIMIT_2, OLD_SLAB_RATE_2, "Slab 5,00,001 to 10,00,000 @ 20%"),
            (OLD_SLAB_LIMIT_2, -1, OLD_SLAB_RATE_3, "Slab above 10,00,000 @ 30%"),
        )
    if age >= OLD_AGE_SENIOR:
        return (
            (0, OLD_SLAB_LIMIT_SENIOR_0, OLD_SLAB_RATE_0, "Slab up to 3,00,000 @ 0%"),
            (OLD_SLAB_LIMIT_SENIOR_0, OLD_SLAB_LIMIT_1, OLD_SLAB_RATE_1, "Slab 3,00,001 to 5,00,000 @ 5%"),
            (OLD_SLAB_LIMIT_1, OLD_SLAB_LIMIT_2, OLD_SLAB_RATE_2, "Slab 5,00,001 to 10,00,000 @ 20%"),
            (OLD_SLAB_LIMIT_2, -1, OLD_SLAB_RATE_3, "Slab above 10,00,000 @ 30%"),
        )
    return (
        (0, OLD_SLAB_LIMIT_NORMAL_0, OLD_SLAB_RATE_0, "Slab up to 2,50,000 @ 0%"),
        (OLD_SLAB_LIMIT_NORMAL_0, OLD_SLAB_LIMIT_1, OLD_SLAB_RATE_1, "Slab 2,50,001 to 5,00,000 @ 5%"),
        (OLD_SLAB_LIMIT_1, OLD_SLAB_LIMIT_2, OLD_SLAB_RATE_2, "Slab 5,00,001 to 10,00,000 @ 20%"),
        (OLD_SLAB_LIMIT_2, -1, OLD_SLAB_RATE_3, "Slab above 10,00,000 @ 30%"),
    )


def _compute_slab_tax_lines(taxable_income, slabs, clause):
    lines = []
    total_tax = 0
    for low, high, rate, label in slabs:
        if taxable_income <= low:
            break
        if high < 0:
            slice_income = taxable_income - low
        else:
            slice_income = min(taxable_income, high) - low
        tax_amt = (slice_income * rate) // PERCENT_BASE
        total_tax += tax_amt
        if tax_amt != 0:
            lines.append({"clause": clause, "label": label, "amount": tax_amt})
    return total_tax, lines


def _compute_slab_tax_total(taxable_income, slabs):
    total_tax = 0
    for low, high, rate, _ in slabs:
        if taxable_income <= low:
            break
        if high < 0:
            slice_income = taxable_income - low
        else:
            slice_income = min(taxable_income, high) - low
        total_tax += (slice_income * rate) // PERCENT_BASE
    return total_tax


def _surcharge_band(taxable_income, bands):
    rate = 0
    threshold = 0
    prev_rate = 0
    for t, r, pr in bands:
        if taxable_income > t:
            threshold = t
            rate = r
            prev_rate = pr
    return threshold, rate, prev_rate


def _apply_surcharge_and_cess(tax_after_rebate, taxable_income, slabs, bands, surcharge_clause):
    lines = []
    threshold, s_rate, prev_rate = _surcharge_band(taxable_income, bands)

    if s_rate == 0 or tax_after_rebate == 0:
        cess = (CESS_RATE * tax_after_rebate) // PERCENT_BASE
        if cess != 0:
            lines.append({"clause": "CESS", "label": "Health and education cess @ 4%", "amount": cess})
        return lines

    # Exact surcharge in hundredths of a rupee (paise)
    surcharge_paise = tax_after_rebate * s_rate
    surcharge_trunc = surcharge_paise // PERCENT_BASE
    lines.append({
        "clause": surcharge_clause,
        "label": "Surcharge @ " + str_rate(s_rate) + "%",
        "amount": surcharge_trunc,
    })

    # Marginal relief check against threshold T
    tax_at_t = _compute_slab_tax_total(threshold, slabs)
    surcharge_at_t_paise = tax_at_t * prev_rate
    limit_paise = PERCENT_BASE * tax_at_t + surcharge_at_t_paise + PERCENT_BASE * (taxable_income - threshold)
    tax_plus_surcharge_paise = PERCENT_BASE * tax_after_rebate + surcharge_paise

    if tax_plus_surcharge_paise > limit_paise:
        relief_paise = tax_plus_surcharge_paise - limit_paise
        relief_trunc = relief_paise // PERCENT_BASE
        if relief_trunc != 0:
            lines.append({
                "clause": "MARGINAL-RELIEF",
                "label": "Marginal relief",
                "amount": -relief_trunc,
            })
        effective_paise = limit_paise
    else:
        effective_paise = tax_plus_surcharge_paise

    cess = (CESS_RATE * effective_paise) // (PERCENT_BASE * PERCENT_BASE)
    if cess != 0:
        lines.append({"clause": "CESS", "label": "Health and education cess @ 4%", "amount": cess})
    return lines


def str_rate(r):
    if r == 10:
        return "10"
    if r == 15:
        return "15"
    if r == 25:
        return "25"
    if r == 37:
        return "37"
    return ""


def _compute_new(p):
    gross_salary = max(0, int(p["gross_salary"]))
    std_ded = min(NEW_STD_DEDUCTION, gross_salary)
    taxable_income = max(0, gross_salary - std_ded)

    slabs = _new_slabs()
    slab_tax, tax_lines = _compute_slab_tax_lines(taxable_income, slabs, "NEW-115BAC(1A)")

    rebate = 0
    if taxable_income <= NEW_87A_INCOME_LIMIT:
        rebate = min(slab_tax, NEW_87A_MAX_REBATE)
    else:
        excess = taxable_income - NEW_87A_INCOME_LIMIT
        if slab_tax > excess:
            rebate = slab_tax - excess

    if rebate != 0:
        tax_lines.append({"clause": "NEW-87A", "label": "Rebate u/s 87A", "amount": -rebate})

    tax_after_rebate = slab_tax - rebate

    new_bands = (
        (NEW_SURCHARGE_THRESHOLD_1, NEW_SURCHARGE_RATE_1, NEW_SURCHARGE_RATE_0),
        (NEW_SURCHARGE_THRESHOLD_2, NEW_SURCHARGE_RATE_2, NEW_SURCHARGE_RATE_1),
        (NEW_SURCHARGE_THRESHOLD_3, NEW_SURCHARGE_RATE_3, NEW_SURCHARGE_RATE_2),
    )
    tax_lines.extend(
        _apply_surcharge_and_cess(tax_after_rebate, taxable_income, slabs, new_bands, "NEW-SURCHARGE")
    )

    total = sum(line["amount"] for line in tax_lines)
    return {"taxable_income": taxable_income, "tax_lines": tax_lines, "total": total}


def _compute_hra_exemption(p):
    rent_paid = int(p["rent_paid"])
    if rent_paid <= 0:
        return 0
    hra_received = max(0, int(p["hra_received"]))
    basic_da = max(0, int(p["basic_da"]))
    metro_pct = OLD_HRA_METRO_PCT if p["metro"] else OLD_HRA_NON_METRO_PCT

    a_scaled = PERCENT_BASE * hra_received
    b_scaled = PERCENT_BASE * rent_paid - OLD_HRA_RENT_PCT * basic_da
    c_scaled = metro_pct * basic_da

    hra_scaled = max(0, min(a_scaled, b_scaled, c_scaled))
    return (2 * hra_scaled + PERCENT_BASE) // (2 * PERCENT_BASE)


def _compute_old(p):
    age = int(p["age"])
    gross_salary = max(0, int(p["gross_salary"]))

    hra_exemption = _compute_hra_exemption(p)
    salary_after_hra = max(0, gross_salary - hra_exemption)

    std_ded = min(OLD_STD_DEDUCTION, salary_after_hra)
    income_from_salary = salary_after_hra - std_ded

    hp_limit = OLD_24B_LIMIT_30K if p["loan_30k_limit"] else OLD_24B_LIMIT_200K
    hp_loss = min(hp_limit, max(0, int(p["home_loan_interest"])))
    gross_total_income = max(0, income_from_salary - hp_loss)

    ded_80c = min(OLD_80C_LIMIT, max(0, int(p["sec_80c"])))
    ded_80ccd1b = min(OLD_80CCD1B_LIMIT, max(0, int(p["nps_80ccd1b"])))

    is_family_senior = p["family_senior"] or age >= OLD_80D_SENIOR_AGE
    self_limit = OLD_80D_SENIOR_LIMIT if is_family_senior else OLD_80D_NORMAL_LIMIT
    ded_80d_self = min(self_limit, max(0, int(p["health_self"])))

    parents_limit = OLD_80D_SENIOR_LIMIT if p["parents_senior"] else OLD_80D_NORMAL_LIMIT
    ded_80d_parents = min(parents_limit, max(0, int(p["health_parents"])))

    total_deductions = min(gross_total_income, ded_80c + ded_80ccd1b + ded_80d_self + ded_80d_parents)
    taxable_income = max(0, gross_total_income - total_deductions)

    slabs = _old_slabs(age)
    slab_tax, tax_lines = _compute_slab_tax_lines(taxable_income, slabs, "OLD-SLABS")

    rebate = 0
    if taxable_income <= OLD_87A_INCOME_LIMIT:
        rebate = min(slab_tax, OLD_87A_MAX_REBATE)

    if rebate != 0:
        tax_lines.append({"clause": "OLD-87A", "label": "Rebate u/s 87A", "amount": -rebate})

    tax_after_rebate = slab_tax - rebate

    old_bands = (
        (OLD_SURCHARGE_THRESHOLD_1, OLD_SURCHARGE_RATE_1, OLD_SURCHARGE_RATE_0),
        (OLD_SURCHARGE_THRESHOLD_2, OLD_SURCHARGE_RATE_2, OLD_SURCHARGE_RATE_1),
        (OLD_SURCHARGE_THRESHOLD_3, OLD_SURCHARGE_RATE_3, OLD_SURCHARGE_RATE_2),
        (OLD_SURCHARGE_THRESHOLD_4, OLD_SURCHARGE_RATE_4, OLD_SURCHARGE_RATE_3),
    )
    tax_lines.extend(
        _apply_surcharge_and_cess(tax_after_rebate, taxable_income, slabs, old_bands, "OLD-SURCHARGE")
    )

    total = sum(line["amount"] for line in tax_lines)
    return {"taxable_income": taxable_income, "tax_lines": tax_lines, "total": total}


def compute(p: dict) -> dict:
    return {
        "new": _compute_new(p),
        "old": _compute_old(p),
    }
