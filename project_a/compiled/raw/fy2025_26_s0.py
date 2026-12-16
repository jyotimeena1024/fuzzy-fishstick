# Constants for Salary-tax rules, FY 2025-26

# NEW-16(ia)
NEW_STD_DEDUCTION = 75000

# NEW-115BAC(1A)
NEW_SLAB_1_UPPER = 400000
NEW_SLAB_1_RATE = 0
NEW_SLAB_2_UPPER = 800000
NEW_SLAB_2_RATE = 5
NEW_SLAB_3_UPPER = 1200000
NEW_SLAB_3_RATE = 10
NEW_SLAB_4_UPPER = 1600000
NEW_SLAB_4_RATE = 15
NEW_SLAB_5_UPPER = 2000000
NEW_SLAB_5_RATE = 20
NEW_SLAB_6_UPPER = 2400000
NEW_SLAB_6_RATE = 25
NEW_SLAB_7_RATE = 30

NEW_SLABS = [
    (0, NEW_SLAB_1_UPPER, NEW_SLAB_1_RATE),
    (NEW_SLAB_1_UPPER, NEW_SLAB_2_UPPER, NEW_SLAB_2_RATE),
    (NEW_SLAB_2_UPPER, NEW_SLAB_3_UPPER, NEW_SLAB_3_RATE),
    (NEW_SLAB_3_UPPER, NEW_SLAB_4_UPPER, NEW_SLAB_4_RATE),
    (NEW_SLAB_4_UPPER, NEW_SLAB_5_UPPER, NEW_SLAB_5_RATE),
    (NEW_SLAB_5_UPPER, NEW_SLAB_6_UPPER, NEW_SLAB_6_RATE),
    (NEW_SLAB_6_UPPER, 0, NEW_SLAB_7_RATE),
]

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

# OLD-10(13A)
OLD_HRA_PERCENT_SALARY = 10
OLD_HRA_METRO_PERCENT = 50
OLD_HRA_NON_METRO_PERCENT = 40

# OLD-24(b)
OLD_HOME_LOAN_NORMAL_LIMIT = 200000
OLD_HOME_LOAN_REPAIR_LIMIT = 30000

# OLD-80C
OLD_80C_LIMIT = 150000

# OLD-80CCD(1B)
OLD_80CCD1B_LIMIT = 50000

# OLD-80D
OLD_80D_NORMAL_LIMIT = 25000
OLD_80D_SENIOR_LIMIT = 50000

# OLD-SLABS
OLD_SLAB_BELOW60_1_UPPER = 250000
OLD_SLAB_BELOW60_1_RATE = 0
OLD_SLAB_BELOW60_2_UPPER = 500000
OLD_SLAB_BELOW60_2_RATE = 5
OLD_SLAB_BELOW60_3_UPPER = 1000000
OLD_SLAB_BELOW60_3_RATE = 20
OLD_SLAB_BELOW60_4_RATE = 30

OLD_SLABS_BELOW_60 = [
    (0, OLD_SLAB_BELOW60_1_UPPER, OLD_SLAB_BELOW60_1_RATE),
    (OLD_SLAB_BELOW60_1_UPPER, OLD_SLAB_BELOW60_2_UPPER, OLD_SLAB_BELOW60_2_RATE),
    (OLD_SLAB_BELOW60_2_UPPER, OLD_SLAB_BELOW60_3_UPPER, OLD_SLAB_BELOW60_3_RATE),
    (OLD_SLAB_BELOW60_3_UPPER, 0, OLD_SLAB_BELOW60_4_RATE),
]

OLD_SLAB_60TO79_1_UPPER = 300000
OLD_SLAB_60TO79_1_RATE = 0
OLD_SLAB_60TO79_2_UPPER = 500000
OLD_SLAB_60TO79_2_RATE = 5
OLD_SLAB_60TO79_3_UPPER = 1000000
OLD_SLAB_60TO79_3_RATE = 20
OLD_SLAB_60TO79_4_RATE = 30

OLD_SLABS_60_TO_79 = [
    (0, OLD_SLAB_60TO79_1_UPPER, OLD_SLAB_60TO79_1_RATE),
    (OLD_SLAB_60TO79_1_UPPER, OLD_SLAB_60TO79_2_UPPER, OLD_SLAB_60TO79_2_RATE),
    (OLD_SLAB_60TO79_2_UPPER, OLD_SLAB_60TO79_3_UPPER, OLD_SLAB_60TO79_3_RATE),
    (OLD_SLAB_60TO79_3_UPPER, 0, OLD_SLAB_60TO79_4_RATE),
]

OLD_SLAB_80PLUS_1_UPPER = 500000
OLD_SLAB_80PLUS_1_RATE = 0
OLD_SLAB_80PLUS_2_UPPER = 1000000
OLD_SLAB_80PLUS_2_RATE = 20
OLD_SLAB_80PLUS_3_RATE = 30

OLD_SLABS_80_AND_ABOVE = [
    (0, OLD_SLAB_80PLUS_1_UPPER, OLD_SLAB_80PLUS_1_RATE),
    (OLD_SLAB_80PLUS_1_UPPER, OLD_SLAB_80PLUS_2_UPPER, OLD_SLAB_80PLUS_2_RATE),
    (OLD_SLAB_80PLUS_2_UPPER, 0, OLD_SLAB_80PLUS_3_RATE),
]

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


def compute_slab_tax_amount(ti: int, slabs: list) -> int:
    total_tax = 0
    for lower, upper, rate in slabs:
        if ti > lower:
            if upper == 0:
                taxable = ti - lower
            else:
                taxable = min(ti, upper) - lower
            total_tax += (taxable * rate) // 100
    return total_tax


def calculate_regime_tax(ti: int, slabs: list, is_new: bool) -> dict:
    tax_lines = []

    # Slab tax calculation
    slab_clause = "NEW-115BAC(1A)" if is_new else "OLD-SLABS"
    total_slab_tax = 0
    for lower, upper, rate in slabs:
        if ti > lower and rate > 0:
            if upper == 0:
                taxable = ti - lower
            else:
                taxable = min(ti, upper) - lower
            tax = (taxable * rate) // 100
            if tax > 0:
                tax_lines.append({
                    "clause": slab_clause,
                    "label": f"Tax at {rate}%",
                    "amount": tax
                })
                total_slab_tax += tax

    # Rebate 87A
    rebate = 0
    if is_new:
        if ti <= NEW_87A_LIMIT:
            rebate = min(total_slab_tax, NEW_87A_MAX_REBATE)
        else:
            excess = ti - NEW_87A_LIMIT
            if total_slab_tax > excess:
                rebate = total_slab_tax - excess
            else:
                rebate = 0
        rebate_clause = "NEW-87A"
    else:
        if ti <= OLD_87A_LIMIT:
            rebate = min(total_slab_tax, OLD_87A_MAX_REBATE)
        else:
            rebate = 0
        rebate_clause = "OLD-87A"

    if rebate > 0:
        tax_lines.append({
            "clause": rebate_clause,
            "label": "Rebate under Section 87A",
            "amount": -rebate
        })

    tax_after_rebate = total_slab_tax - rebate

    # Surcharge & Marginal Relief
    if is_new:
        if ti > NEW_SURCHARGE_T3:
            s_threshold = NEW_SURCHARGE_T3
            s_rate = NEW_SURCHARGE_R3
            s_rate_at_t = NEW_SURCHARGE_R2
        elif ti > NEW_SURCHARGE_T2:
            s_threshold = NEW_SURCHARGE_T2
            s_rate = NEW_SURCHARGE_R2
            s_rate_at_t = NEW_SURCHARGE_R1
        elif ti > NEW_SURCHARGE_T1:
            s_threshold = NEW_SURCHARGE_T1
            s_rate = NEW_SURCHARGE_R1
            s_rate_at_t = 0
        else:
            s_threshold = 0
            s_rate = 0
            s_rate_at_t = 0
        surcharge_clause = "NEW-SURCHARGE"
    else:
        if ti > OLD_SURCHARGE_T4:
            s_threshold = OLD_SURCHARGE_T4
            s_rate = OLD_SURCHARGE_R4
            s_rate_at_t = OLD_SURCHARGE_R3
        elif ti > OLD_SURCHARGE_T3:
            s_threshold = OLD_SURCHARGE_T3
            s_rate = OLD_SURCHARGE_R3
            s_rate_at_t = OLD_SURCHARGE_R2
        elif ti > OLD_SURCHARGE_T2:
            s_threshold = OLD_SURCHARGE_T2
            s_rate = OLD_SURCHARGE_R2
            s_rate_at_t = OLD_SURCHARGE_R1
        elif ti > OLD_SURCHARGE_T1:
            s_threshold = OLD_SURCHARGE_T1
            s_rate = OLD_SURCHARGE_R1
            s_rate_at_t = 0
        else:
            s_threshold = 0
            s_rate = 0
            s_rate_at_t = 0
        surcharge_clause = "OLD-SURCHARGE"

    if s_rate > 0:
        surcharge_raw = (tax_after_rebate * s_rate) // 100

        # MARGINAL-RELIEF
        tax_at_t = compute_slab_tax_amount(s_threshold, slabs)
        surcharge_at_t = (tax_at_t * s_rate_at_t) // 100
        cap = tax_at_t + surcharge_at_t + (ti - s_threshold)

        if 100 * tax_after_rebate + tax_after_rebate * s_rate > 100 * cap:
            surcharge_final = cap - tax_after_rebate
            marginal_relief = surcharge_raw - surcharge_final

            if surcharge_raw > 0:
                tax_lines.append({
                    "clause": surcharge_clause,
                    "label": "Surcharge",
                    "amount": surcharge_raw
                })
            if marginal_relief > 0:
                tax_lines.append({
                    "clause": "MARGINAL-RELIEF",
                    "label": "Marginal relief",
                    "amount": -marginal_relief
                })
            cess_base_num = 100 * cap
        else:
            if surcharge_raw > 0:
                tax_lines.append({
                    "clause": surcharge_clause,
                    "label": "Surcharge",
                    "amount": surcharge_raw
                })
            cess_base_num = 100 * tax_after_rebate + tax_after_rebate * s_rate
    else:
        cess_base_num = 100 * tax_after_rebate

    # Cess
    cess = (CESS_RATE * cess_base_num) // 10000
    if cess > 0:
        tax_lines.append({
            "clause": "CESS",
            "label": "Health and Education Cess",
            "amount": cess
        })

    total = sum(line["amount"] for line in tax_lines)
    return {
        "taxable_income": ti,
        "tax_lines": tax_lines,
        "total": total
    }


def compute(p: dict) -> dict:
    age = p["age"]
    gross_salary = p["gross_salary"]
    basic_da = p["basic_da"]
    hra_received = p["hra_received"]
    rent_paid = p["rent_paid"]
    metro = p["metro"]
    sec_80c = p["sec_80c"]
    nps_80ccd1b = p["nps_80ccd1b"]
    health_self = p["health_self"]
    family_senior = p["family_senior"]
    health_parents = p["health_parents"]
    parents_senior = p["parents_senior"]
    home_loan_interest = p["home_loan_interest"]
    loan_30k_limit = p["loan_30k_limit"]

    # NEW REGIME
    # NEW-16(ia)
    new_sd = min(NEW_STD_DEDUCTION, gross_salary)
    new_taxable_income = max(0, gross_salary - new_sd)
    new_res = calculate_regime_tax(new_taxable_income, NEW_SLABS, True)

    # OLD REGIME
    # OLD-16(ia)
    old_sd = min(OLD_STD_DEDUCTION, gross_salary)

    # OLD-10(13A)
    if rent_paid <= 0 or hra_received <= 0 or basic_da <= 0:
        hra_exemption = 0
    else:
        term_a_num = 100 * hra_received
        term_b_num = 100 * rent_paid - OLD_HRA_PERCENT_SALARY * basic_da
        percent_c = OLD_HRA_METRO_PERCENT if metro else OLD_HRA_NON_METRO_PERCENT
        term_c_num = percent_c * basic_da

        min_num = min(term_a_num, term_b_num, term_c_num)
        if min_num <= 0:
            hra_exemption = 0
        else:
            hra_exemption = (2 * min_num + 100) // 200

    # OLD-24(b)
    loan_limit = OLD_HOME_LOAN_REPAIR_LIMIT if loan_30k_limit else OLD_HOME_LOAN_NORMAL_LIMIT
    home_loan_deduction = min(home_loan_interest, loan_limit)

    # Gross Total Income (GTI)
    salary_income = gross_salary - old_sd - hra_exemption
    gti = max(0, salary_income - home_loan_deduction)

    # OLD-80C
    sec_80c_allowed = min(sec_80c, OLD_80C_LIMIT)

    # OLD-80CCD(1B)
    nps_allowed = min(nps_80ccd1b, OLD_80CCD1B_LIMIT)

    # OLD-80D
    self_limit = OLD_80D_SENIOR_LIMIT if (family_senior or age >= 60) else OLD_80D_NORMAL_LIMIT
    self_allowed = min(health_self, self_limit)
    parents_limit = OLD_80D_SENIOR_LIMIT if parents_senior else OLD_80D_NORMAL_LIMIT
    parents_allowed = min(health_parents, parents_limit)
    sec_80d_allowed = self_allowed + parents_allowed

    # OLD-80A(2)
    total_via_requested = sec_80c_allowed + nps_allowed + sec_80d_allowed
    total_via_allowed = min(gti, total_via_requested)
    old_taxable_income = max(0, gti - total_via_allowed)

    # OLD-SLABS
    if age >= 80:
        old_slabs = OLD_SLABS_80_AND_ABOVE
    elif age >= 60:
        old_slabs = OLD_SLABS_60_TO_79
    else:
        old_slabs = OLD_SLABS_BELOW_60

    old_res = calculate_regime_tax(old_taxable_income, old_slabs, False)

    return {
        "new": new_res,
        "old": old_res
    }
