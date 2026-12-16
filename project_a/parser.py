"""Plain language -> TaxInput, or clarifying questions. Never a guess.

Division of labour:
  LLM   finds every statement in the text and copies the exact words it came from.
  Rules check each quote really is in the text, re-read the number from the quote themselves, convert
        months to years, spot contradictions, and decide what is still missing.
So the LLM can miss something (the person then sees a question or the "assumed zero" note) but it cannot
put a number into the calculation that the person did not write.
"""
import json
import re
from dataclasses import dataclass, field

from common import llm
from project_a.model import TaxInput

AMOUNTS = ("gross_salary", "basic_da", "hra_received", "rent_paid", "sec_80c", "nps_80ccd1b", "health_self", "health_parents", "home_loan_interest")
NEEDS_PERIOD = {"gross_salary", "basic_da", "hra_received", "rent_paid"}
CLEARLY_ANNUAL = 500_000  # "salary 15 lakh" with no period is a yearly figure; "salary 80,000" could be either
METROS = r"\b(mumbai|bombay|delhi|dilli|kolkata|calcutta|chennai|madras)\b"

QUESTIONS = {
    "age": "What is the highest age you reach during this financial year? (60 and 80 change the old-regime slabs.)",
    "gross_salary": "What is your gross salary for the full year, before any deductions (not CTC or in-hand)?",
    "basic_da": "What is your basic salary plus dearness allowance for the year? It limits the HRA exemption.",
    "hra_received": "How much HRA did you receive in the year? (Enter 0 if your salary has no HRA.)",
    "rent_paid": "How much rent did you pay in the year? (Enter 0 if none.)",
    "metro": "Which city did you live in while paying this rent? Mumbai, Delhi, Kolkata and Chennai have a higher HRA limit.",
    "sec_80c": "How much did you invest under Section 80C this year (PF, PPF, ELSS, LIC and so on)?",
    "nps_80ccd1b": "How much did you yourself put into NPS under Section 80CCD(1B) this year?",
    "health_self": "How much health-insurance premium did you pay this year for yourself, spouse and children, and how much for your parents?",
    "family_senior": "Is anyone covered by your own family's health policy 60 or older?",
    "health_parents": "How much health-insurance premium did you pay for your parents this year?",
    "parents_senior": "Is either of your parents 60 or older?",
    "home_loan_interest": "How much of your home-loan payments this year was interest? (The bank's interest certificate shows it.)",
    "self_occupied": "Do you live in the house the loan is for? (Rented-out property is outside what this service covers.)",
    "loan_30k_limit": "Was the loan to buy or build the house, and taken after 1 April 1999?",
}
FACT_FIELDS = (*AMOUNTS, "age", "age_group", "ctc", "in_hand", "health_unclear_who", "home_loan_emi", "city", "family_senior", "parent_age", "parents_senior", "self_occupied", "loan_30k_limit")
SCHEMA = {
    "type": "object",
    "properties": {
        "facts": {"type": "array", "items": {
            "type": "object",
            "properties": {
                "field": {"type": "string", "enum": list(FACT_FIELDS)},
                "quote": {"type": "string"},
                "amount": {"type": ["number", "null"]},
                "period": {"type": "string", "enum": ["year", "month", "unstated"]},
                "flag": {"type": ["boolean", "null"]},
            },
            "required": ["field", "quote", "amount", "period", "flag"]}},
        "not_covered": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["facts", "not_covered"],
}
PROMPT = """Extract tax facts from a message written by a salaried person in India (English, Hindi or Hinglish).
List EVERY statement, including repeated or conflicting ones, as separate facts. Do not resolve conflicts, infer or calculate.

For each fact: quote = the exact characters copied from the message, short but including the number and its period;
amount = the single number in rupees (1 lakh = 100000, 1 crore = 10000000), not multiplied by 12;
period = "month", "year", or "unstated" if the message does not say; flag = true/false for yes/no fields, otherwise null.
If an amount is a range, list each end as its own fact. If something is mentioned with no number, use amount null.

Fields:
gross_salary (only if described as gross, or just "salary"/"earn"); ctc (CTC, LPA package); in_hand (take-home, in-hand)
basic_da; hra_received (HRA paid by employer); rent_paid (rent the person pays as a tenant; 0 if they say they pay none)
sec_80c (PF, PPF, ELSS, LIC, tuition, total 80C; 0 if they say none); nps_80ccd1b (own NPS contribution)
health_self (health premium for self, spouse, children); health_parents (premium for parents); health_unclear_who (premium, but not said for whom)
home_loan_interest (interest part only); home_loan_emi (EMI or total repayment)
age (the person's own age as a number); age_group (own age only as a word such as "senior citizen")
city (where they live while renting; one fact per city); self_occupied (flag: do they live in the house with the loan)
parent_age (one fact per parent); parents_senior (flag, only if they literally say parents are or are not senior citizens)
family_senior (flag: spouse or child covered is 60+, or said to be under 60); loan_30k_limit (flag true: repair loan or loan before April 1999)

not_covered: short quotes about other income (interest, rent received, capital gains, business), employer NPS, or other deductions.

Message:
<message>
{text}
</message>"""

_UNITS = {"crore": 10_000_000, "crores": 10_000_000, "cr": 10_000_000, "lakh": 100_000, "lakhs": 100_000, "lac": 100_000, "lacs": 100_000, "l": 100_000, "lpa": 100_000,
          "k": 1_000, "thousand": 1_000, "hazaar": 1_000, "hazar": 1_000, "hajar": 1_000}
_WORDS = {"ek": 1, "do": 2, "teen": 3, "char": 4, "paanch": 5, "das": 10, "barah": 12, "pandrah": 15, "bees": 20, "pachas": 50, "dedh": 1.5, "dhai": 2.5,
          "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "ten": 10, "twelve": 12, "fifteen": 15, "twenty": 20, "fifty": 50}
_UNIT_RE = "|".join(sorted(_UNITS, key=len, reverse=True))
_AMOUNT_RE = re.compile(rf"(?<![\w.])(\d[\d,]*(?:\.\d+)?|{'|'.join(_WORDS)})\s*({_UNIT_RE})?(?![a-z0-9])", re.I)
NONE_RE = re.compile(r"\b(no|not|nothing|none|nahi|nahin|zero|don't|didn't|never|koi nahi)\b", re.I)


def read_amounts(text: str) -> list[int]:
    """Every number a person could mean in `text`, in rupees."""
    out = []
    for num, unit in _AMOUNT_RE.findall(text.replace("₹", " ")):
        if num.lower() in _WORDS:
            if not unit:
                continue  # "do" or "one" alone is an ordinary word
            n = _WORDS[num.lower()]
        else:
            n = float(num.replace(",", ""))
        out.append(round(n * _UNITS.get(unit.lower(), 1)))
    return out


@dataclass
class Parsed:
    input: TaxInput | None
    questions: list[tuple[str, str]] = field(default_factory=list)  # (topic, question)
    notes: list[str] = field(default_factory=list)                  # assumptions shown with the answer


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", s.replace("’", "'")).strip().lower()


def build(facts: list[dict], not_covered: list[str], text: str) -> Parsed:
    """Deterministic half: turn extracted facts into an input, or into questions."""
    ask: dict[str, str] = {}
    source, values, flags, notes = _norm(text), {}, {}, []

    def question(topic, why=""):
        ask.setdefault(topic, f"{why} {QUESTIONS[topic]}".strip())

    topic_of = {"ctc": "gross_salary", "in_hand": "gross_salary", "age_group": "age", "health_unclear_who": "health_self",
                "home_loan_emi": "home_loan_interest", "city": "metro", "parent_age": "parents_senior"}
    present = set()
    for f in facts:
        name, quote, amount = f["field"], f["quote"], f["amount"]
        topic = topic_of.get(name, name)
        present.add(name)
        if not quote.strip() or _norm(quote) not in source:
            question(topic, "I could not match this to your message.")
            continue
        if name in ("ctc", "in_hand", "age_group", "health_unclear_who", "home_loan_emi"):
            continue
        if name == "city":
            flags.setdefault("metro", set()).add(bool(re.search(METROS, quote, re.I)))
        elif name in ("family_senior", "parents_senior", "self_occupied", "loan_30k_limit"):
            if f["flag"] is None:
                question(topic)
            else:
                flags.setdefault(name, set()).add(f["flag"])
        elif amount is None:
            question(topic, "You mentioned this without an amount.")
        else:
            amount = round(amount)
            if amount not in read_amounts(quote) and not (amount == 0 and NONE_RE.search(quote)):
                question(topic, f"I am not sure I read \"{quote}\" correctly.")
                continue
            if name == "parent_age":
                values.setdefault("parent_age", set()).add(amount)
                continue
            if name in AMOUNTS and f["period"] == "month":
                amount *= 12
            elif name in NEEDS_PERIOD and f["period"] == "unstated" and 0 < amount < CLEARLY_ANNUAL:
                question(topic, f"Is \"{quote}\" per month or per year?")
                continue
            values.setdefault(name, set()).add(amount)

    for name, seen in list(values.items()):
        if name != "parent_age" and len(seen) > 1:
            question(name, f"You gave different figures ({', '.join(f'{v:,}' for v in sorted(seen))}).")
    ages = values.pop("parent_age", set())
    if ages:
        # either parent being 60+ is enough, so ages 66 and 58 do not conflict with each other
        flags.setdefault("parents_senior", set()).add(max(ages) >= 60)
    for name, seen in flags.items():
        if len(seen) > 1:
            question(name, "Your message says two different things about this.")
    got = {k: next(iter(v)) for k, v in values.items()}
    yes = {k: next(iter(v)) for k, v in flags.items()}

    # What is missing? Ask only when the answer could change the tax.
    for name in ("gross_salary", "age"):
        if name not in got:
            question(name)
    if got.get("rent_paid") != 0 and ({"rent_paid", "hra_received"} & (present | got.keys())):
        if got.get("hra_received") != 0:
            for name in ("rent_paid", "hra_received", "basic_da"):
                if name not in got:
                    question(name)
            if "metro" not in yes:
                question("metro")
    if "health_unclear_who" in present:
        question("health_self", "Who does the health policy cover?")
    if got.get("health_parents", 0) > 25_000 and "parents_senior" not in yes:
        question("parents_senior")
    if got.get("health_self", 0) > 25_000 and got.get("age", 60) < 60 and "family_senior" not in yes:
        question("family_senior")
    if "home_loan_emi" in present and "home_loan_interest" not in got:
        question("home_loan_interest")
    if got.get("home_loan_interest"):
        if yes.get("self_occupied") is not True:
            question("self_occupied")
        elif "loan_30k_limit" not in yes:
            notes.append("Assumed the home loan was to buy or build the house and was taken after 1 April 1999.")
    if got.get("basic_da", 0) + got.get("hra_received", 0) > got.get("gross_salary", 10**12):
        question("gross_salary", "Basic plus HRA comes to more than your gross salary.")
    if not_covered:
        notes.append("Not included in this calculation: " + "; ".join(not_covered))
    if ask:
        return Parsed(None, list(ask.items()), notes)

    zero = [n for n in ("sec_80c", "nps_80ccd1b", "health_self", "health_parents", "home_loan_interest", "hra_received") if n not in got]
    if zero:
        notes.append("Not mentioned, so counted as zero: " + ", ".join(zero))
    try:
        p = TaxInput(**got, **{k: v for k, v in yes.items() if k != "self_occupied"})
    except ValueError as e:
        return Parsed(None, [("gross_salary", f"These figures do not fit together ({e}). {QUESTIONS['gross_salary']}")], notes)
    return Parsed(p, [], notes)


def parse(text: str, model: str = llm.FLASH, sample: int = 0) -> tuple[Parsed, dict]:
    rec = llm.generate("a_parse", PROMPT.format(text=text), SCHEMA, model, "low", sample)
    try:
        d = json.loads(rec["text"])
    except json.JSONDecodeError:
        return Parsed(None, [(t, QUESTIONS[t]) for t in ("gross_salary", "age")]), rec
    return build(d["facts"], d["not_covered"], text), rec


# --- Rules-only baseline, to test whether the LLM earns its place ---
_KEYWORDS = [  # first match in a clause wins
    ("ctc", r"\bctc\b|\blpa\b"), ("in_hand", r"in-?hand|take-?home"), ("home_loan_emi", r"\bemi\b"),
    ("health_parents", r"(parent|papa|mummy|mother|father).*(health|insurance|mediclaim|premium)|(health|insurance|mediclaim|premium).*(parent|papa|mummy)"),
    ("health_self", r"health|mediclaim"), ("home_loan_interest", r"interest|byaaj"), ("hra_received", r"\bhra\b"), ("basic_da", r"\bbasic\b"),
    ("rent_paid", r"\brent\b|kiraya|kiraye"), ("nps_80ccd1b", r"\bnps\b|80ccd"), ("sec_80c", r"80c\b|\bppf\b|\belss\b|\blic\b|\bpf\b"),
    ("gross_salary", r"gross|salary|earn|\bpay\b"), ("age", r"\bage\b|umar|years old|yrs|year old|saal (ka|ki)|i'?m \d|i am \d"),
]


def parse_regex(text: str) -> Parsed:
    facts = []
    for clause in re.split(r"[.;!?\n]\s+|,\s+|\band\b|\baur\b|;", text):
        nums = [n for n in _AMOUNT_RE.finditer(clause)]
        for m in re.finditer(METROS + r"|bangalore|bengaluru|pune|gurgaon|noida|hyderabad", clause, re.I):
            facts.append({"field": "city", "quote": m.group(0), "amount": None, "period": "unstated", "flag": None})
        name = next((n for n, rx in _KEYWORDS if re.search(rx, clause, re.I)), None)
        if not name or not nums:
            continue
        amounts = [a for a in read_amounts(clause) if a not in (80, 1961)]
        if name == "age":
            amounts = [a for a in amounts if 15 < a < 110]
        elif name != "age":
            amounts = [a for a in amounts if a >= 1000]
        period = "month" if re.search(r"month|mahin", clause, re.I) else "year" if re.search(r"year|annual|annum|saal|\bpa\b", clause, re.I) else "unstated"
        facts += [{"field": name, "quote": clause.strip(), "amount": a, "period": period, "flag": None} for a in amounts[:1]]
    if re.search(r"live in|rehte|our home", text, re.I):
        facts.append({"field": "self_occupied", "quote": text, "amount": None, "period": "unstated", "flag": True})
    return build(facts, [], text)


def score(gold, parsed: Parsed) -> str:
    """exact | wrong_silent | over_asked | asked_right | asked_wrong | guessed_silent"""
    if isinstance(gold, dict):
        if parsed.input is None:
            return "over_asked"
        return "exact" if parsed.input == TaxInput(**gold) else "wrong_silent"
    if parsed.input is not None:
        return "guessed_silent"
    return "asked_right" if gold <= {t for t, _ in parsed.questions} else "asked_wrong"
