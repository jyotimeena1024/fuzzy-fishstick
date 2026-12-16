NEW_STD_DEDUCTION = 75_000  # NEW-16(ia)
NEW_SLABS = (  # NEW-115BAC(1A)
    (3_00_000, 0),
    (7_00_000, 5),
    (10_00_000, 10),
    (12_00_000, 15),
    (15_00_000, 20),
    (None, 30),
)
NEW_REBATE_LIMIT = 7_00_000  # NEW-87A
NEW_REBATE_MAX = 25_000  # NEW-87A
NEW_SURCHARGE_BANDS = (  # NEW-SURCHARGE
    (50_00_000, 0),
    (1_00_00_000, 10),
    (2_00_00_000, 15),
    (None, 25),
)

OLD_STD_DEDUCTION = 50_000  # OLD-16(ia)
OLD_HRA_RENT_PCT = 10  # OLD-10(13A)
OLD_HRA_METRO_PCT = 50  # OLD-10(13A)
OLD_HRA_NON_METRO_PCT = 40  # OLD-10(13A)
OLD_HOME_LOAN_LIMIT = 2_00_000  # OLD-24(b)
OLD_HOME_LOAN_REPAIR_LIMIT = 30_000  # OLD-24(b)
OLD_80C_LIMIT = 1_50_000  # OLD-80C
OLD_80CCD1B_LIMIT = 50_000  # OLD-80CCD(1B)
OLD_80D_LIMIT = 25_000  # OLD-80D
OLD_80D_SENIOR_LIMIT = 50_000  # OLD-80D
OLD_SENIOR_AGE = 60  # OLD-80D, OLD-SLABS
OLD_SUPER_SENIOR_AGE = 80  # OLD-SLABS
OLD_SLABS_BELOW_60 = (  # OLD-SLABS
    (2_50_000, 0),
    (5_00_000, 5),
    (10_00_000, 20),
    (None, 30),
)
OLD_SLABS_60_TO_79 = (  # OLD-SLABS
    (3_00_000, 0),
    (5_00_000, 5),
    (10_00_000, 20),
    (None, 30),
)
OLD_SLABS_80_PLUS = (  # OLD-SLABS
    (5_00_000, 0),
    (10_00_000, 20),
    (None, 30),
)
OLD_REBATE_LIMIT = 5_00_000  # OLD-87A
OLD_REBATE_MAX = 12_500  # OLD-87A
OLD_SURCHARGE_BANDS = (  # OLD-SURCHARGE
    (50_00_000, 0),
    (1_00_00_000, 10),
    (2_00_00_000, 15),
    (5_00_00_000, 25),
    (None, 37),
)

CESS_RATE = 4  # CESS
PERCENT_BASE = 100  # ROUNDING


def _slab_tax_lines(taxable_income: int, slabs: tuple, clause: str) -> tuple:
    lines = []
    total_tax = 0
    prev_limit = 0
    for upper, rate in slabs:
        if taxable_income <= prev_limit:
            break
        if upper is None:
            slab_income = taxable_income - prev_limit
            label = f"Slab above {prev_limit} @ {rate}%"
        else:
            slab_income = min(taxable_income, upper) - prev_limit
            label = f"Slab {prev_limit + 1} to {upper} @ {rate}%"
        tax = (slab_income * rate) // PERCENT_BASE
        if tax > 0:
            lines.append({"clause": clause, "label": label, "amount": tax})
            total_tax += tax
        if upper is None or taxable_income <= upper:
            break
        prev_limit = upper
    return total_tax, lines


def _slab_tax_amount(taxable_income: int, slabs: tuple) -> int:
    total_tax = 0
    prev_limit = 0
    for upper, rate in slabs:
        if taxable_income <= prev_limit:
            break
        if upper is None:
            slab_income = taxable_income - prev_limit
        else:
            slab_income = min(taxable_income, upper) - prev_limit
        total_tax += (slab_income * rate) // PERCENT_BASE
        if upper is None or taxable_income <= upper:
            break
        prev_limit = upper
    return total_tax


def _apply_surcharge_and_cess(
    taxable_income: int,
    tax_after_rebate: int,
    slabs: tuple,
    surcharge_bands: tuple,
    surcharge_clause: str,
    lines: list,
) -> int:
    if tax_after_rebate <= 0:
        return 0

    rate = 0
    prev_threshold = None
    prev_rate = 0
    last_threshold = None
    last_rate = 0
    for threshold, band_rate in surcharge_bands:
        if threshold is None or taxable_income <= threshold:
            rate = band_rate
            prev_threshold = last_threshold
            prev_rate = last_rate
            break
        last_threshold = threshold
        last_rate = band_rate

    net_surcharge_paise = 0
    net_surcharge_shown = 0
    if rate > 0:
        gross_surcharge_paise = tax_after_rebate * rate
        gross_surcharge_shown = gross_surcharge_paise // PERCENT_BASE
        net_surcharge_paise = gross_surcharge_paise
        net_surcharge_shown = gross_surcharge_shown

        if gross_surcharge_shown > 0:
            lines.append(
                {
                    "clause": surcharge_clause,
                    "label": f"Surcharge @ {rate}%",
                    "amount": gross_surcharge_shown,
                }
            )

        if prev_threshold is not None:
            tax_at_t = _slab_tax_amount(prev_threshold, slabs)
            surcharge_at_t_paise = tax_at_t * prev_rate
            cap_paise = (
                tax_at_t * PERCENT_BASE
                + surcharge_at_t_paise
                + (taxable_income - prev_threshold) * PERCENT_BASE
            )
            tax_plus_gross_paise = tax_after_rebate * PERCENT_BASE + gross_surcharge_paise
            if tax_plus_gross_paise > cap_paise:
                net_surcharge_paise = cap_paise - tax_after_rebate * PERCENT_BASE
                net_surcharge_shown = net_surcharge_paise // PERCENT_BASE
                relief_shown = gross_surcharge_shown - net_surcharge_shown
                if relief_shown > 0:
                    lines.append(
                        {
                            "clause": "MARGINAL-RELIEF",
                            "label": "Marginal relief",
                            "amount": -relief_shown,
                        }
                    )

    tax_plus_net_surcharge_paise = tax_after_rebate * PERCENT_BASE + net_surcharge_paise
    cess = (tax_plus_net_surcharge_paise * CESS_RATE) // (PERCENT_BASE * PERCENT_BASE)
    if cess > 0:
        lines.append(
            {
                "clause": "CESS",
                "label": f"Health & Education Cess @ {CESS_RATE}%",
                "amount": cess,
            }
        )

    return tax_after_rebate + net_surcharge_shown + cess


def _compute_hra_exemption(p: dict) -> int:
    hra_received = max(0, p["hra_received"])
    basic_da = max(0, p["basic_da"])
    rent_paid = max(0, p["rent_paid"])
    if rent_paid <= 0 or hra_received <= 0 or basic_da <= 0:
        return 0

    pct = OLD_HRA_METRO_PCT if p["metro"] else OLD_HRA_NON_METRO_PCT
    opt_a = hra_received * PERCENT_BASE
    opt_b = rent_paid * PERCENT_BASE - basic_da * OLD_HRA_RENT_PCT
    opt_c = basic_da * pct
    best = min(opt_a, opt_b, opt_c)
    if best <= 0:
        return 0
    return (2 * best + PERCENT_BASE) // (2 * PERCENT_BASE)


def _compute_new(p: dict) -> dict:
    gross_salary = max(0, p["gross_salary"])
    std_ded = min(NEW_STD_DEDUCTION, gross_salary)
    taxable_income = max(0, gross_salary - std_ded)

    tax, lines = _slab_tax_lines(taxable_income, NEW_SLABS, "NEW-115BAC(1A)")

    rebate = 0
    if taxable_income <= NEW_REBATE_LIMIT:
        rebate = min(tax, NEW_REBATE_MAX)
    elif tax > (taxable_income - NEW_REBATE_LIMIT):
        rebate = tax - (taxable_income - NEW_REBATE_LIMIT)

    if rebate > 0:
        lines.append({"clause": "NEW-87A", "label": "Rebate u/s 87A", "amount": -rebate})

    tax_after_rebate = tax - rebate
    total = _apply_surcharge_and_cess(
        taxable_income,
        tax_after_rebate,
        NEW_SLABS,
        NEW_SURCHARGE_BANDS,
        "NEW-SURCHARGE",
        lines,
    )
    return {"taxable_income": taxable_income, "tax_lines": lines, "total": total}


def _compute_old(p: dict) -> dict:
    age = p["age"]
    gross_salary = max(0, p["gross_salary"])
    hra_exemption = _compute_hra_exemption(p)
    salary_after_hra = max(0, gross_salary - hra_exemption)
    std_ded = min(OLD_STD_DEDUCTION, salary_after_hra)
    income_from_salary = salary_after_hra - std_ded

    loan_limit = OLD_HOME_LOAN_REPAIR_LIMIT if p["loan_30k_limit"] else OLD_HOME_LOAN_LIMIT
    hp_loss = min(max(0, p["home_loan_interest"]), loan_limit)
    gti = max(0, income_from_salary - hp_loss)

    ded_80c = min(max(0, p["sec_80c"]), OLD_80C_LIMIT)
    ded_80ccd1b = min(max(0, p["nps_80ccd1b"]), OLD_80CCD1B_LIMIT)

    is_family_senior = True if (p["family_senior"] or age >= OLD_SENIOR_AGE) else False
    self_limit = OLD_80D_SENIOR_LIMIT if is_family_senior else OLD_80D_LIMIT
    parents_limit = OLD_80D_SENIOR_LIMIT if p["parents_senior"] else OLD_80D_LIMIT
    ded_80d = min(max(0, p["health_self"]), self_limit) + min(
        max(0, p["health_parents"]), parents_limit
    )

    chapter_vi_a = min(gti, ded_80c + ded_80ccd1b + ded_80d)
    taxable_income = max(0, gti - chapter_vi_a)

    if age >= OLD_SUPER_SENIOR_AGE:
        slabs = OLD_SLABS_80_PLUS
    elif age >= OLD_SENIOR_AGE:
        slabs = OLD_SLABS_60_TO_79
    else:
        slabs = OLD_SLABS_BELOW_60

    tax, lines = _slab_tax_lines(taxable_income, slabs, "OLD-SLABS")

    rebate = 0
    if taxable_income <= OLD_REBATE_LIMIT:
        rebate = min(tax, OLD_REBATE_MAX)

    if rebate > 0:
        lines.append({"clause": "OLD-87A", "label": "Rebate u/s 87A", "amount": -rebate})

    tax_after_rebate = tax - rebate
    total = _apply_surcharge_and_cess(
        taxable_income,
        tax_after_rebate,
        slabs,
        OLD_SURCHARGE_BANDS,
        "OLD-SURCHARGE",
        lines,
    )
    return {"taxable_income": taxable_income, "tax_lines": lines, "total": total}


def compute(p: dict) -> dict:
    return {"new": _compute_new(p), "old": _compute_old(p)}
