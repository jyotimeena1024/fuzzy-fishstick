"""The structured input every implementation receives. All amounts are whole rupees for the full financial year."""
from dataclasses import asdict, dataclass, fields


@dataclass(frozen=True)
class TaxInput:
    age: int                           # highest age reached during the financial year
    gross_salary: int                  # before any exemption or deduction, includes HRA
    basic_da: int = 0                  # basic + dearness allowance (only matters for HRA)
    hra_received: int = 0
    rent_paid: int = 0
    metro: bool = False                # lives in Mumbai, Delhi, Kolkata or Chennai
    sec_80c: int = 0
    nps_80ccd1b: int = 0               # employee's own extra NPS contribution
    health_self: int = 0               # 80D premium for self / spouse / children
    family_senior: bool = False        # anyone in that group is 60+ (implied if age >= 60)
    health_parents: int = 0            # 80D premium for parents
    parents_senior: bool = False
    home_loan_interest: int = 0        # self-occupied house
    loan_30k_limit: bool = False       # repair loan, or borrowed before 1 Apr 1999

    def __post_init__(self):
        for f in fields(self):
            v = getattr(self, f.name)
            if f.type is bool or f.type == "bool":
                if not isinstance(v, bool):
                    raise ValueError(f"{f.name} must be true or false, got {v!r}")
            elif isinstance(v, bool) or not isinstance(v, int) or v < 0:
                raise ValueError(f"{f.name} must be a whole number >= 0, got {v!r}")
        if self.age > 120:
            raise ValueError(f"age {self.age} is not plausible")
        if self.basic_da + self.hra_received > self.gross_salary:
            raise ValueError("basic + HRA cannot exceed gross salary")

    def to_dict(self):
        return asdict(self)
