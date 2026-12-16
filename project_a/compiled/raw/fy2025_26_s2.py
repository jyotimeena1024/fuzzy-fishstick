# NEW-16(ia)
NEW_STD_DEDUCTION = 75000

# NEW-115BAC(1A)
NEW_SLAB1_LIMIT = 400000
NEW_SLAB2_LIMIT = 800000
NEW_SLAB3_LIMIT = 1200000
NEW_SLAB4_LIMIT = 1600000
NEW_SLAB5_LIMIT = 2000000
NEW_SLAB6_LIMIT = 2400000

NEW_RATE_5 = 5
NEW_RATE_10 = 10
NEW_RATE_15 = 15
NEW_RATE_20 = 20
NEW_RATE_25 = 25
NEW_RATE_30 = 30

# NEW-87A
NEW_87A_LIMIT = 1200000
NEW_87A_MAX_REBATE = 60000

# NEW-SURCHARGE
NEW_SURCHARGE_T1 = 5000000
NEW_SURCHARGE_R1 = 10
NEW_SURCHARGE_T2 = 10000000
NEW_SURCHARGE_R2 = 15
NEW_SURCHARGE_T3 = 20000000
NEW_SURCHARGE_R3 = 25

# OLD-16(ia)
OLD_STD_DEDUCTION = 50000

# OLD-24(b)
OLD_HOME_LOAN_MAX_NORMAL = 200000
OLD_HOME_LOAN_MAX_REPAIR = 30000

# OLD-80C
OLD_80C_MAX = 150000

# OLD-80CCD(1B)
OLD_80CCD1B_MAX = 50000

# OLD-80D
OLD_80D_SELF_NON_SR = 25000
OLD_80D_SELF_SR = 50000
OLD_80D_PARENTS_NON_SR = 25000
OLD_80D_PARENTS_SR = 50000

# OLD-SLABS
OLD_SLAB_BELOW60_1 = 250000
OLD_SLAB_BELOW60_2 = 500000
OLD_SLAB_BELOW60_3 = 1000000

OLD_SLAB_60TO79_1 = 300000
OLD_SLAB_60TO79_2 = 500000
OLD_SLAB_60TO79_3 = 1000000

OLD_SLAB_80PLUS_1 = 500000
OLD_SLAB_80PLUS_2 = 1000000

OLD_RATE_5 = 5
OLD_RATE_20 = 20
OLD_RATE_30 = 30

# OLD-87A
OLD_87A_LIMIT = 500000
OLD_87A_MAX_REBATE = 12500

# OLD-SURCHARGE
OLD_SURCHARGE_T1 = 5000000
OLD_SURCHARGE_R1 = 10
OLD_SURCHARGE_T2 = 10000000
OLD_SURCHARGE_R2 = 15
OLD_SURCHARGE_T3 = 20000000
OLD_SURCHARGE_R3 = 25
OLD_SURCHARGE_T4 = 50000000
OLD_SURCHARGE_R4 = 37

# CESS
CESS_RATE = 4


def _calc_new_slabs(ti: int):
    lines = []
    tot = 0
    slabs = [
        (NEW_SLAB1_LIMIT, NEW_SLAB2_LIMIT, NEW_RATE_5, "Tax at 5% on Rs 4,00,001 to Rs 8,00,000"),
        (NEW_SLAB2_LIMIT, NEW_SLAB3_LIMIT, NEW_RATE_10, "Tax at 10% on Rs 8,00,001 to Rs 12,00,000"),
        (NEW_SLAB3_LIMIT, NEW_SLAB4_LIMIT, NEW_RATE_15, "Tax at 15% on Rs 12,00,001 to Rs 16,00,000"),
        (NEW_SLAB4_LIMIT, NEW_SLAB5_LIMIT, NEW_RATE_20, "Tax at 20% on Rs 16,00,001 to Rs 20,00,000"),
        (NEW_SLAB5_LIMIT, NEW_SLAB6_LIMIT, NEW_RATE_25, "Tax at 25% on Rs 20,00,001 to Rs 24,00,000"),
        (NEW_SLAB6_LIMIT, None, NEW_RATE_30, "Tax at 30% above Rs 24,00,000"),
    ]
    for low, high, rate, label in slabs:
        if ti > low:
            taxable = ti - low if high is None else min(ti, high) - low
            tax = (taxable * rate) // 100
            if tax > 0:
                lines.append({"clause": "NEW-115BAC(1A)", "label": label, "amount": tax})
                tot += tax
    return lines, tot


def _calc_old_slabs(ti: int, age: int):
    lines = []
    tot = 0
    if age >= 80:
        slabs = [
            (OLD_SLAB_80PLUS_1, OLD_SLAB_80PLUS_2, OLD_RATE_20, "Tax at 20% on Rs 5,00,001 to Rs 10,00,000"),
            (OLD_SLAB_80PLUS_2, None, OLD_RATE_30, "Tax at 30% above Rs 10,00,000"),
        ]
    elif age >= 60:
        slabs = [
            (OLD_SLAB_60TO79_1, OLD_SLAB_60TO79_2, OLD_RATE_5, "Tax at 5% on Rs 3,00,001 to Rs 5,00,000"),
            (OLD_SLAB_60TO79_2, OLD_SLAB_60TO79_3, OLD_RATE_20, "Tax at 20% on Rs 5,00,001 to Rs 10,00,000"),
            (OLD_SLAB_60TO79_3, None, OLD_RATE_30, "Tax at 30% above Rs 10,00,000"),
        ]
    else:
        slabs = [
            (OLD_SLAB_BELOW60_1, OLD_SLAB_BELOW60_2, OLD_RATE_5, "Tax at 5% on Rs 2,50,001 to Rs 5,00,000"),
            (OLD_SLAB_BELOW60_2, OLD_SLAB_BELOW60_3, OLD_RATE_20, "Tax at 20% on Rs 5,00,001 to Rs 10,00,000"),
            (OLD_SLAB_BELOW60_3, None, OLD_RATE_30, "Tax at 30% above Rs 10,00,000"),
        ]
    for low, high, rate, label in slabs:
        if ti > low:
            taxable = ti - low if high is None else min(ti, high) - low
            tax = (taxable * rate) // 100
            if tax > 0:
                lines.append({"clause": "OLD-SLABS", "label": label, "amount": tax})
                tot += tax
    return lines, tot


def _calc_new_rebate(ti: int, slab_tax: int):
    if ti <= NEW_87A_LIMIT:
        return min(slab_tax, NEW_87A_MAX_REBATE)
    elif ti > NEW_87A_LIMIT:
        excess = ti - NEW_87A_LIMIT
        if slab_tax > excess:
            return slab_tax - excess
    return 0


def _calc_old_rebate(ti: int, slab_tax: int):
    if ti <= OLD_87A_LIMIT:
        return min(slab_tax, OLD_87A_MAX_REBATE)
    return 0


def _calc_surcharge_and_relief(regime: str, ti: int, tax_after_rebate: int, age: int):
    if regime == "new":
        if ti > NEW_SURCHARGE_T3:
            T, rate, r_lower = NEW_SURCHARGE_T3, NEW_SURCHARGE_R3, NEW_SURCHARGE_R2
        elif ti > NEW_SURCHARGE_T2:
            T, rate, r_lower = NEW_SURCHARGE_T2, NEW_SURCHARGE_R2, NEW_SURCHARGE_R1
        elif ti > NEW_SURCHARGE_T1:
            T, rate, r_lower = NEW_SURCHARGE_T1, NEW_SURCHARGE_R1, 0
        else:
            return 0, 0
    else:
        if ti > OLD_SURCHARGE_T4:
            T, rate, r_lower = OLD_SURCHARGE_T4, OLD_SURCHARGE_R4, OLD_SURCHARGE_R3
        elif ti > OLD_SURCHARGE_T3:
            T, rate, r_lower = OLD_SURCHARGE_T3, OLD_SURCHARGE_R3, OLD_SURCHARGE_R2
        elif ti > OLD_SURCHARGE_T2:
            T, rate, r_lower = OLD_SURCHARGE_T2, OLD_SURCHARGE_R2, OLD_SURCHARGE_R1
        elif ti > OLD_SURCHARGE_T1:
            T, rate, r_lower = OLD_SURCHARGE_T1, OLD_SURCHARGE_R1, 0
        else:
            return 0, 0

    raw_surcharge = (tax_after_rebate * rate) // 100

    if regime == "new":
        _, tax_at_T = _calc_new_slabs(T)
        rebate_at_T = _calc_new_rebate(T, tax_at_T)
        tax_after_rebate_at_T = tax_at_T - rebate_at_T
    else:
        _, tax_at_T = _calc_old_slabs(T, age)
        rebate_at_T = _calc_old_rebate(T, tax_at_T)
        tax_after_rebate_at_T = tax_at_T - rebate_at_T

    surcharge_at_T = (tax_after_rebate_at_T * r_lower) // 100
    max_allowed = tax_after_rebate_at_T + surcharge_at_T + (ti - T)

    excess = (tax_after_rebate + raw_surcharge) - max_allowed
    marginal_relief = min(raw_surcharge, max(0, excess))

    return raw_surcharge, marginal_relief


def compute(p: dict) -> dict:
    age = p.get("age", 0)
    gross_salary = p.get("gross_salary", 0)

    # --- NEW REGIME ---
    std_ded_new = min(NEW_STD_DEDUCTION, gross_salary)
    ti_new = max(0, gross_salary - std_ded_new)

    slab_lines_new, total_slab_tax_new = _calc_new_slabs(ti_new)
    rebate_new = _calc_new_rebate(ti_new, total_slab_tax_new)
    tax_after_rebate_new = max(0, total_slab_tax_new - rebate_new)

    raw_surch_new, relief_new = _calc_surcharge_and_relief("new", ti_new, tax_after_rebate_new, age)
    net_surch_new = raw_surch_new - relief_new
    tax_plus_surch_new = tax_after_rebate_new + net_surch_new
    cess_new = (tax_plus_surch_new * CESS_RATE) // 100
    total_new = tax_plus_surch_new + cess_new

    tax_lines_new = []
    for line in slab_lines_new:
        if line["amount"] > 0:
            tax_lines_new.append(line)
    if rebate_new > 0:
        tax_lines_new.append({"clause": "NEW-87A", "label": "Section 87A Rebate", "amount": -rebate_new})
    if raw_surch_new > 0:
        tax_lines_new.append({"clause": "NEW-SURCHARGE", "label": "Surcharge", "amount": raw_surch_new})
    if relief_new > 0:
        tax_lines_new.append({"clause": "MARGINAL-RELIEF", "label": "Marginal Relief on Surcharge", "amount": -relief_new})
    if cess_new > 0:
        tax_lines_new.append({"clause": "CESS", "label": "Health and Education Cess", "amount": cess_new})

    # --- OLD REGIME ---
    std_ded_old = min(OLD_STD_DEDUCTION, gross_salary)

    # HRA exemption
    hra_received = p.get("hra_received", 0)
    rent_paid = p.get("rent_paid", 0)
    basic_da = p.get("basic_da", 0)
    metro = p.get("metro", False)

    if rent_paid <= 0 or hra_received <= 0:
        hra_exemption = 0
    else:
        num_a = 10 * hra_received
        num_b = 10 * rent_paid - basic_da
        num_c = 5 * basic_da if metro else 4 * basic_da
        min_num = min(num_a, num_b, num_c)
        if min_num <= 0:
            hra_exemption = 0
        else:
            hra_exemption = (2 * min_num + 10) // 20

    # Home loan interest
    loan_30k_limit = p.get("loan_30k_limit", False)
    home_loan_interest = p.get("home_loan_interest", 0)
    loan_limit = OLD_HOME_LOAN_MAX_REPAIR if loan_30k_limit else OLD_HOME_LOAN_MAX_NORMAL
    home_loan_ded = min(home_loan_interest, loan_limit)

    gti = max(0, gross_salary - std_ded_old - hra_exemption - home_loan_ded)

    # Deductions
    sec_80c = min(p.get("sec_80c", 0), OLD_80C_MAX)
    nps_80ccd1b = min(p.get("nps_80ccd1b", 0), OLD_80CCD1B_MAX)

    family_sr = p.get("family_senior", False) or (age >= 60)
    self_limit = OLD_80D_SELF_SR if family_sr else OLD_80D_SELF_NON_SR
    health_self = min(p.get("health_self", 0), self_limit)

    parents_sr = p.get("parents_senior", False)
    parents_limit = OLD_80D_PARENTS_SR if parents_sr else OLD_80D_PARENTS_NON_SR
    health_parents = min(p.get("health_parents", 0), parents_limit)

    ded_80d = health_self + health_parents
    total_deductions = min(sec_80c + nps_80ccd1b + ded_80d, gti)

    ti_old = max(0, gti - total_deductions)

    slab_lines_old, total_slab_tax_old = _calc_old_slabs(ti_old, age)
    rebate_old = _calc_old_rebate(ti_old, total_slab_tax_old)
    tax_after_rebate_old = max(0, total_slab_tax_old - rebate_old)

    raw_surch_old, relief_old = _calc_surcharge_and_relief("old", ti_old, tax_after_rebate_old, age)
    net_surch_old = raw_surch_old - relief_old
    tax_plus_surch_old = tax_after_rebate_old + net_surch_old
    cess_old = (tax_plus_surch_old * CESS_RATE) // 100
    total_old = tax_plus_surch_old + cess_old

    tax_lines_old = []
    for line in slab_lines_old:
        if line["amount"] > 0:
            tax_lines_old.append(line)
    if rebate_old > 0:
        tax_lines_old.append({"clause": "OLD-87A", "label": "Section 87A Rebate", "amount": -rebate_old})
    if raw_surch_old > 0:
        tax_lines_old.append({"clause": "OLD-SURCHARGE", "label": "Surcharge", "amount": raw_surch_old})
    if relief_old > 0:
        tax_lines_old.append({"clause": "MARGINAL-RELIEF", "label": "Marginal Relief on Surcharge", "amount": -relief_old})
    if cess_old > 0:
        tax_lines_old.append({"clause": "CESS", "label": "Health and Education Cess", "amount": cess_old})

    return {
        "new": {
            "taxable_income": ti_new,
            "tax_lines": tax_lines_new,
            "total": total_new,
        },
        "old": {
            "taxable_income": ti_old,
            "tax_lines": tax_lines_old,
            "total": total_old,
        },
    }
