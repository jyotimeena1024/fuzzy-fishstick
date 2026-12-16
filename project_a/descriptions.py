"""50 plain-language descriptions with the right outcome, written before the parser.

Third item: a dict = the description is complete and must parse to exactly this input;
a set = the system must not answer yet and must ask about (at least) these topics.
"""
L = 100_000

DESCRIPTIONS = [
    # --- complete, English ---
    ("en01", "I'm 29 and earn 12 lakh a year gross. No investments, I live with my parents.", dict(age=29, gross_salary=12*L)),
    ("en02", "Age 34. Annual gross salary Rs 18,50,000. I put 1.5 lakh in PPF and ELSS under 80C and 50,000 in NPS under 80CCD(1B).", dict(age=34, gross_salary=1850000, sec_80c=150000, nps_80ccd1b=50000)),
    ("en03", "Gross salary is 95,000 per month, I am 41 years old, nothing to declare.", dict(age=41, gross_salary=1140000)),
    ("en04", "I am 45. Yearly gross salary 24 lakh, basic 10 lakh a year, HRA received 5 lakh a year. I pay rent of 40,000 a month in Mumbai.", dict(age=45, gross_salary=24*L, basic_da=10*L, hra_received=5*L, rent_paid=480000, metro=True)),
    ("en05", "38 yrs, gross 16 lakh per annum, basic 6.4 lakh per annum, HRA 3.2 lakh per annum, rent 25k per month in Bangalore. 80C fully used, 1.5 lakh.", dict(age=38, gross_salary=16*L, basic_da=640000, hra_received=320000, rent_paid=300000, metro=False, sec_80c=150000)),
    ("en06", "I'm 52 with a gross annual salary of 32 lakh. Home loan on the flat we live in: interest paid this year was 2,40,000. 80C investments 1,50,000.", dict(age=52, gross_salary=32*L, home_loan_interest=240000, sec_80c=150000)),
    ("en07", "Age: 36; Gross annual salary: 2100000; 80C: 120000; Health insurance for self and wife (both under 60): 22000; Health insurance for parents (mother is 66): 48000", dict(age=36, gross_salary=21*L, sec_80c=120000, health_self=22000, health_parents=48000, parents_senior=True)),
    ("en08", "I turn 60 in January this financial year. Gross annual salary 9.6 lakh. I pay 42,000 a year for my own health cover.", dict(age=60, gross_salary=960000, health_self=42000)),
    ("en09", "81 year old consultant on payroll, gross salary 14 lakh for the year, no deductions at all.", dict(age=81, gross_salary=14*L)),
    ("en10", "I make 1.2 crore a year gross, I'm 47, and I max out 80C (1.5 lakh) and NPS 50k.", dict(age=47, gross_salary=12000000, sec_80c=150000, nps_80ccd1b=50000)),
    ("en11", "Software engineer, 27, gross CTC aside my gross salary on Form 16 is 1,475,000 for the year. Invested 80,000 in ELSS.", dict(age=27, gross_salary=1475000, sec_80c=80000)),
    ("en12", "Hi! Quick one: gross salary 7.75 lakh this year, I'm 25. That's everything.", dict(age=25, gross_salary=775000)),
    ("en13", "I am 33, gross pay 20 lakh a year, basic pay 8 lakh a year, HRA 4 lakh a year. I live in Gurgaon and pay 35,000 rent every month.", dict(age=33, gross_salary=20*L, basic_da=8*L, hra_received=4*L, rent_paid=420000, metro=False)),
    ("en14", "My gross salary is Rs. 11,00,000 a year and I'm 58. Premium for my parents' health policy is Rs 60,000 a year; they are 82 and 79.", dict(age=58, gross_salary=11*L, health_parents=60000, parents_senior=True)),
    # --- complete, Hinglish ---
    ("hi01", "Meri umar 31 saal hai, saalana gross salary 15 lakh hai. 80C mein 1.5 lakh daala hai.", dict(age=31, gross_salary=15*L, sec_80c=150000)),
    ("hi02", "Bhai gross salary 80 hazaar mahina hai, age 28, koi investment nahi kiya.", dict(age=28, gross_salary=960000)),
    ("hi03", "Main 44 ka hoon, gross 22 lakh saal ka. Ghar ka loan chal raha hai, usi ghar mein rehte hain, is saal byaaj 1,80,000 bhara. PPF 1 lakh.", dict(age=44, gross_salary=22*L, home_loan_interest=180000, sec_80c=100000)),
    ("hi04", "Delhi mein kiraye pe rehta hoon, 30,000 mahina rent. Gross salary 18 lakh saalana, basic 7.2 lakh saalana, HRA 3.6 lakh saalana. Umar 35.", dict(age=35, gross_salary=18*L, basic_da=720000, hra_received=360000, rent_paid=360000, metro=True)),
    ("hi05", "Papa 67 ke hain, unka health insurance main bharta hoon 38,000 saal ka. Meri gross salary 13 lakh saal ki, umar 32.", dict(age=32, gross_salary=13*L, health_parents=38000, parents_senior=True)),
    ("hi06", "umar 39, gross salary saal ki 10.5 lakh, LIC + PF milake 90 hazaar, NPS alag se 30 hazaar (80CCD1B)", dict(age=39, gross_salary=1050000, sec_80c=90000, nps_80ccd1b=30000)),
    ("hi07", "Main 62 saal ki hoon, saalana gross salary 8,40,000. Apna mediclaim 35,000 ka hai saal ka.", dict(age=62, gross_salary=840000, health_self=35000)),
    ("hi08", "Pune mein rehti hoon, kiraya 18 hazaar mahina. Gross 9 lakh saal, basic 4 lakh saal, HRA 1.6 lakh saal. Age 26.", dict(age=26, gross_salary=9*L, basic_da=4*L, hra_received=160000, rent_paid=216000, metro=False)),
    ("hi09", "Gross salary dhai lakh mahina hai, umar 42, 80C full 1.5 lakh.", dict(age=42, gross_salary=30*L, sec_80c=150000)),
    ("hi10", "saalana gross 55 lakh, umar 50 saal, aur kuch nahi", dict(age=50, gross_salary=55*L)),
    # --- incomplete: must ask ---
    ("in01", "I earn 15 lakh a year gross. How much tax do I pay?", {"age"}),
    ("in02", "I'm 30 and I have put 1.5 lakh in PPF. Which regime is better?", {"gross_salary"}),
    ("in03", "Age 37, gross salary 19 lakh a year. I pay 28,000 rent a month in Chennai.", {"basic_da", "hra_received"}),
    ("in04", "Gross salary 17 lakh a year, basic 7 lakh a year, HRA 3 lakh a year, age 29, rent 22,000 a month.", {"metro"}),
    ("in05", "I am 40, gross salary 25 lakh a year, and I pay 45,000 a year for my parents' health insurance.", {"parents_senior"}),
    ("in06", "I'm 43, gross 28 lakh per year. Home loan EMI is 52,000 a month on the house we live in.", {"home_loan_interest"}),
    ("in07", "Meri salary achhi hai, umar 36, tax kitna lagega?", {"gross_salary"}),
    ("in08", "My CTC is 24 LPA and I'm 31.", {"gross_salary"}),
    ("in09", "In-hand 85,000 aata hai har mahine, umar 29.", {"gross_salary"}),
    ("in10", "I'm a senior citizen with a gross salary of 12 lakh a year.", {"age"}),
    ("in11", "Age 46, gross annual salary 30 lakh. I claim home loan interest of 3 lakh a year.", {"self_occupied"}),
    ("in12", "I'm 34, gross salary 14 lakh a year, health insurance premium 30,000 a year.", {"health_self"}),
    ("in13", "gross 16 lakh saalana, umar 33, HRA milta hai 3 lakh saal ka, basic 6 lakh saal ka, Kolkata mein rehta hoon", {"rent_paid"}),
    ("in14", "Salary 80,000, age 28.", {"gross_salary"}),
    ("in15", "Hello, can you calculate my tax?", {"age", "gross_salary"}),
    ("in16", "I'm 35, gross salary 20 lakh a year, and I have some investments under 80C.", {"sec_80c"}),
    # --- contradictory or ambiguous: must ask ---
    ("co01", "I'm 32. My gross salary is 12 lakh a year. With a gross annual salary of 15 lakh, which regime should I take?", {"gross_salary"}),
    ("co02", "I am 28 years old, gross salary 10 lakh a year. Being 61, do I get the senior citizen slab?", {"age"}),
    ("co03", "Gross salary 8 lakh a year, basic 9 lakh a year, HRA 3 lakh a year, rent 20,000 a month in Delhi, age 35.", {"gross_salary"}),
    ("co04", "Umar 38, gross 18 lakh saal. Main apne khud ke ghar mein rehta hoon, rent nahi deta. Rent 25,000 mahina deta hoon Mumbai mein, HRA 3 lakh saal, basic 7 lakh saal.", {"rent_paid"}),
    ("co05", "I'm 45, gross 22 lakh a year. 80C: 1.5 lakh. Actually I invested nothing under 80C this year.", {"sec_80c"}),
    ("co06", "gross salary 1,00,000 per month i.e. 10 lakh per year, age 30", {"gross_salary"}),
    ("co07", "My parents are 55 and 52, both senior citizens. I pay 40,000 a year for their health insurance. I'm 30, gross salary 16 lakh a year.", {"parents_senior"}),
    ("co08", "Age 41, gross salary 26 lakh a year, home loan interest 2 lakh a year on our home. We have rented that house out and don't live there.", {"self_occupied"}),
    ("co09", "Meri gross salary 14-16 lakh saal ke beech hai, umar 34.", {"gross_salary"}),
    ("co10", "I'm 36, gross annual salary 21 lakh, basic 8 lakh a year, HRA 4 lakh a year, rent 30,000 a month. Half the year in Mumbai, half in Pune.", {"metro"}),
]

assert len(DESCRIPTIONS) == 50 and len({d[0] for d in DESCRIPTIONS}) == 50
