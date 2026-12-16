# NEW-16(ia)
NEW_STD_DEDUCTION = 75000

# NEW-115BAC(1A)
NEW_SLABS = (
    (0, 400000, 0, "Tax at 0% up to Rs 4,00,000"),
    (400000, 800000, 5, "Tax at 5% on Rs 4,00,001 to Rs 8,00,000"),
    (800000, 1200000, 10, "Tax at 10% on Rs 8,00,001 to Rs 12,00,000"),
    (1200000, 1600000, 15, "Tax at 15% on Rs 12,00,001 to Rs 16,00,000"),
    (1600000, 2000000, 20, "Tax at 20% on Rs 16,00,001 to Rs 20,00,000"),
    (2000000, 2400000, 25, "Tax at 25% on Rs 20,00,001 to Rs 24,00,000"),
    (2400000, None, 30, "Tax at 30% above Rs 24,00,000"),
)

# NEW-87A
NEW_87A_LIMIT = 1200000
NEW_87A_MAX_REBATE = 60000

# NEW-SURCHARGE
NEW_SURCHARGE_THRESHOLDS = (
    (20000000, 25),
    (10000000, 15),
    (5000000, 10),
)

# OLD-16(ia)
OLD_STD_DEDUCTION = 50000

# OLD-10(13A)
HRA_RENT_DA_PCT = 10
HRA_NON_METRO_PCT = 40
HRA_METRO_PCT = 50

# OLD-24(b)
OLD_24B_LIMIT_REPAIR = 30000
OLD_24B_LIMIT_NORMAL = 200000

# OLD-80C
OLD_80C_LIMIT = 150000

# OLD-80CCD(1B)
OLD_80CCD1B_LIMIT = 50000

# OLD-80D
OLD_80D_LIMIT_NORMAL = 25000
OLD_80D_LIMIT_SENIOR = 50000
OLD_80D_SENIOR_AGE = 60

# OLD-SLABS
OLD_SLABS_BELOW_60 = (
    (0, 250000, 0, "Tax at 0% up to Rs 2,50,000"),
    (250000, 500000, 5, "Tax at 5% on Rs 2,50,001 to Rs 5,00,000"),
    (500000, 1000000, 20, "Tax at 20% on Rs 5,00,001 to Rs 10,00,000"),
    (1000000, None, 30, "Tax at 30% above Rs 10,00,000"),
)

OLD_SLABS_60_TO_79 = (
    (0, 300000, 0, "Tax at 0% up to Rs 3,00,000"),
    (300000, 500000, 5, "Tax at 5% on Rs 3,00,001 to Rs 5,00,000"),
    (500000, 1000000, 20, "Tax at 20% on Rs 5,00,001 to Rs 10,00,000"),
    (1000000, None, 30, "Tax at 30% above Rs 10,00,000"),
)

OLD_SLABS_80_PLUS = (
    (0, 500000, 0, "Tax at 0% up to Rs 5,00,000"),
    (500000, 1000000, 20, "Tax at 20% on Rs 5,00,001 to Rs 10,00,000"),
    (1000000, None, 30, "Tax at 30% above Rs 10,00,000"),
)

# OLD-87A
OLD_87A_LIMIT = 500000
OLD_87A_MAX_REBATE = 12500

# OLD-SURCHARGE
OLD_SURCHARGE_THRESHOLDS = (
    (50000000, 37),
    (20000000, 25),
    (10000000, 15),
    (5000000, 10),
)

# CESS
CESS_RATE = 4


def _get_slabs(regime: str, age: int):
    if regime == "new":
        return NEW_SLABS
    if age >= 80:
        return OLD_SLABS_80_PLUS
    if age >= 60:
        return OLD_SLABS_60_TO_79
    return OLD_SLABS_BELOW_60


def _get_tax_after_rebate(regime: str, age: int, income: int) -> int:
    slabs = _get_slabs(regime, age)
    tax_before_rebate = 0
    for low, high, rate, _label in slabs:
        if income > low:
            slab_inc = (income - low) if high is None else (min(income, high) - low)
            tax_before_rebate += (slab_inc * rate) // 100

    rebate = 0
    if regime == "new":
        if income <= NEW_87A_LIMIT:
            rebate = min(tax_before_rebate, NEW_87A_MAX_REBATE)
        else:
            excess = income - NEW_87A_LIMIT
            rebate = max(0, tax_before_rebate - excess)
    else:
        if income <= OLD_87A_LIMIT:
            rebate = min(tax_before_rebate, OLD_87A_MAX_REBATE)

    return max(0, tax_before_rebate - rebate)


def _compute_regime_tax(regime: str, age: int, taxable_income: int) -> dict:
    slabs = _get_slabs(regime, age)
    slab_clause = "NEW-115BAC(1A)" if regime == "new" else "OLD-SLABS"
    rebate_clause = "NEW-87A" if regime == "new" else "OLD-87A"
    surch_clause = "NEW-SURCHARGE" if regime == "new" else "OLD-SURCHARGE"
    surch_thresholds = NEW_SURCHARGE_THRESHOLDS if regime == "new" else OLD_SURCHARGE_THRESHOLDS

    tax_lines = []
    tax_before_rebate = 0

    for low, high, rate, label in slabs:
        if taxable_income > low:
            slab_inc = (taxable_income - low) if high is None else (min(taxable_income, high) - low)
            amt = (slab_inc * rate) // 100
            tax_before_rebate += amt
            if amt > 0:
                tax_lines.append({"clause": slab_clause, "label": label, "amount": amt})

    rebate = 0
    if regime == "new":
        if taxable_income <= NEW_87A_LIMIT:
            rebate = min(tax_before_rebate, NEW_87A_MAX_REBATE)
        else:
            excess = taxable_income - NEW_87A_LIMIT
            rebate = max(0, tax_before_rebate - excess)
    else:
        if taxable_income <= OLD_87A_LIMIT:
            rebate = min(tax_before_rebate, OLD_87A_MAX_REBATE)

    if rebate > 0:
        tax_lines.append({"clause": rebate_clause, "label": "Rebate under section 87A", "amount": -rebate})

    tax_after_rebate = max(0, tax_before_rebate - rebate)

    surch_rate = 0
    thresh_T = None
    rate_at_T = 0

    for idx, (thresh, rate) in enumerate(surch_thresholds):
        if taxable_income > thresh:
            surch_rate = rate
            thresh_T = thresh
            if idx + 1 < len(surch_thresholds):
                rate_at_T = surch_thresholds[idx + 1][1]
            else:
                rate_at_T = 0
            break

    net_surcharge = 0
    surch_shown = 0
    marginal_relief = 0
    cap = 0
    has_mr = False

    if surch_rate > 0 and thresh_T is not None:
        surch_shown = (tax_after_rebate * surch_rate) // 100

        tax_at_T = _get_tax_after_rebate(regime, age, thresh_T)
        surch_at_T = (tax_at_T * rate_at_T) // 100
        cap = tax_at_T + surch_at_T + (taxable_income - thresh_T)

        if tax_after_rebate * (100 + surch_rate) > 100 * cap:
            has_mr = True
            net_surcharge = cap - tax_after_rebate
            marginal_relief = surch_shown - net_surcharge
        else:
            net_surcharge = surch_shown

    if surch_shown > 0:
        tax_lines.append({"clause": surch_clause, "label": "Surcharge", "amount": surch_shown})

    if marginal_relief > 0:
        tax_lines.append({"clause": "MARGINAL-RELIEF", "label": "Marginal relief on surcharge", "amount": -marginal_relief})

    if has_mr:
        cess = (CESS_RATE * cap) // 100
    else:
        if surch_rate == 0:
            cess = (CESS_RATE * tax_after_rebate) // 100
        else:
            cess = (CESS_RATE * tax_after_rebate * (100 + surch_rate)) // 10000

    if cess > 0:
        tax_lines.append({"clause": "CESS", "label": "Health and education cess", "amount": cess})

    total = tax_after_rebate + net_surcharge + cess

    return {
        "taxable_income": taxable_income,
        "tax_lines": tax_lines,
        "total": total,
    }


def compute(p: dict) -> dict:
    age = p["age"]
    gross_sal = p["gross_salary"]

    # NEW REGIME
    std_ded_new = min(NEW_STD_DEDUCTION, gross_sal)
    taxable_inc_new = max(0, gross_sal - std_ded_new)
    res_new = _compute_regime_tax("new", age, taxable_inc_new)

    # OLD REGIME
    hra_rec = p["hra_received"]
    rent = p["rent_paid"]
    basic = p["basic_da"]
    is_metro = p["metro"]

    hra_exemption = 0
    if rent > 0 and hra_rec > 0 and basic > 0:
        val_a = 100 * hra_rec
        val_b = 100 * rent - HRA_RENT_DA_PCT * basic
        pct_c = HRA_METRO_PCT if is_metro else HRA_NON_METRO_PCT
        val_c = pct_c * basic
        if val_b > 0:
            least_100 = min(val_a, val_b, val_c)
            if least_100 > 0:
                hra_exemption = (2 * least_100 + 100) // 200

    hra_exemption = min(hra_exemption, gross_sal)
    sal_after_hra = max(0, gross_sal - hra_exemption)

    std_ded_old = min(OLD_STD_DEDUCTION, sal_after_hra)
    sal_after_sd = sal_after_hra - std_ded_old

    limit_24b = OLD_24B_LIMIT_REPAIR if p["loan_30k_limit"] else OLD_24B_LIMIT_NORMAL
    home_loan_ded = min(p["home_loan_interest"], limit_24b)
    gti = max(0, sal_after_sd - home_loan_ded)

    ded_80c = min(p["sec_80c"], OLD_80C_LIMIT)
    ded_80ccd1b = min(p["nps_80ccd1b"], OLD_80CCD1B_LIMIT)

    fam_senior = p["family_senior"] or (age >= OLD_80D_SENIOR_AGE)
    limit_fam = OLD_80D_LIMIT_SENIOR if fam_senior else OLD_80D_LIMIT_NORMAL
    ded_fam = min(p["health_self"], limit_fam)

    limit_parents = OLD_80D_LIMIT_SENIOR if p["parents_senior"] else OLD_80D_LIMIT_NORMAL
    ded_parents = min(p["health_parents"], limit_parents)

    total_80d = ded_fam + ded_parents
    proposed_via = ded_80c + ded_80ccd1b + total_80d
    allowed_via = min(proposed_via, gti)

    taxable_inc_old = max(0, gti - allowed_via)
    res_old = _compute_regime_tax("old", age, taxable_inc_old)

    return {"new": res_new, "old": res_old}
