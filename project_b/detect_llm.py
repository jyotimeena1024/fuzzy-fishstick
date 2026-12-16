"""Detector family (c): LLM review, in two forms.

review_sample  one general prompt over a 30-row sample, asked for all 12 problems at once.
judge_*        a narrow yes/no question about one distinct value (Gemini Decision 2). Used for the three
               problems that need reading: mismatched descriptor, contradiction, personal data.
"""
import json

import numpy as np
import pandas as pd

from common import llm
from project_b.inject import PROBLEMS, inject
from project_b.schema import COLUMNS

SAMPLE_ROWS, BAD_ROWS = 30, 3
DESCRIBE = {
    "schema_change": "a declared column is missing or renamed", "type_change": "a whole column arrives as the wrong type, e.g. numbers as strings",
    "date_format_switch": "some dates use a different format from the rest", "lat_lon_swapped": "latitude and longitude are swapped",
    "exact_duplicate": "a row is an exact copy of another", "near_duplicate": "a row is the same request as another with a slightly changed time or text",
    "null_spike": "one agency's rows have far too many nulls in a column", "closed_before_created": "closed_date is earlier than created_date",
    "zip_borough_mismatch": "the ZIP code is not in the stated borough", "complaint_descriptor_mismatch": "the descriptor does not belong to the complaint type",
    "resolution_contradicts_status": "the resolution text contradicts the status", "personal_data": "free text contains a private person's phone, email or name (city offices' own contact details are fine)",
}
SCHEMA = {"type": "object", "properties": {"findings": {"type": "array", "items": {"type": "object", "properties": {
    "problem": {"type": "string", "enum": list(PROBLEMS)}, "rows": {"type": "array", "items": {"type": "integer"}},
    "column": {"type": "string"}, "explanation": {"type": "string"}}, "required": ["problem", "rows", "column", "explanation"]}}}, "required": ["findings"]}


def review_prompt(sample: pd.DataFrame) -> str:
    rows = [[i] + [None if pd.isna(v) else v for v in r] for i, r in enumerate(sample.astype(object).to_numpy().tolist())]
    return f"""You check batches of NYC 311 service requests before they reach a dashboard. Report only real problems; most rows are fine.

Declared columns and types: {json.dumps(COLUMNS)}
Problems to look for: {json.dumps(DESCRIBE)}
List the row numbers for each finding (empty if it concerns a whole column). In the explanation quote the offending value and say what was expected, in one sentence.

Columns in this batch: {json.dumps(["row"] + list(sample.columns))}
""" + "\n".join(json.dumps(r, ensure_ascii=False) for r in rows)


def build_sample(batch: pd.DataFrame, problem: str | None, seed: int):
    """30 rows: 27 clean neighbours and 3 corrupted ones (or a 30-row cut of the batch for whole-batch problems)."""
    rng = np.random.default_rng([seed, 5])
    if problem is None:
        return batch.sample(SAMPLE_ROWS, random_state=seed).reset_index(drop=True), {"rows": np.array([], int)}
    bad, truth = inject(batch, problem, 0.01, rng)
    if "rows" not in truth:
        return bad.sample(SAMPLE_ROWS, random_state=seed).reset_index(drop=True), truth
    hit = rng.choice(truth["rows"], BAD_ROWS, replace=False)
    with_original = []
    if problem in ("exact_duplicate", "near_duplicate"):  # the original must be visible or nothing can be found
        key = ["complaint_type", "latitude", "longitude", "closed_date"]
        for h in hit:
            same = (bad[key].astype(str) == bad.loc[h, key].astype(str)).all(axis=1).to_numpy()
            with_original.append(next(i for i in np.flatnonzero(same) if i < len(batch)))
    clean = np.setdiff1d(np.arange(len(bad)), np.concatenate([truth["rows"], with_original]).astype(int))
    pick = np.unique(np.concatenate([hit, with_original, rng.choice(clean, SAMPLE_ROWS - len(set(hit) | set(with_original)), replace=False)]).astype(int))
    pick = rng.permutation(pick)
    return bad.iloc[pick].reset_index(drop=True), {**truth, "rows": np.array([int(np.flatnonzero(pick == h)[0]) for h in hit]), "originals": [int(np.flatnonzero(pick == o)[0]) for o in with_original]}


def review_sample(sample: pd.DataFrame, model: str = llm.LITE) -> tuple[list[dict], dict]:
    rec = llm.generate("b_review", review_prompt(sample), SCHEMA, model, "low")
    try:
        return json.loads(rec["text"])["findings"], rec
    except (json.JSONDecodeError, KeyError):
        return [], rec


def noul(instructions, yes, no):
    return {"type": "noul", "instructions": instructions, "criteria": {"true_description": yes, "false_description": no}}


Q_MISMATCH = noul("Is this descriptor impossible for this complaint type in New York City's 311 system?",
                  "The descriptor is about a different subject from the complaint type.", "The descriptor is a plausible detail of the complaint type, even if unusual.")
Q_CONTRADICT = noul("Does the resolution text contradict the status of the request?",
                    "Status is Closed but the text says work has not been done or the matter is still open; or status is not closed but the text says the work is finished.",
                    "Text and status fit together. Closing because of a referral, no access, no violation, wrong agency or an outside process is normal.")
Q_PERSONAL = noul("Does the text contain a private individual's name, phone number or email address?",
                  "It names a private person, or gives a personal phone number or email.", "It only has city agencies, offices, programs, hotlines or websites, or no contact details.")


def judge_pair(complaint_type: str, descriptor: str) -> tuple[float, dict]:
    rec = llm.decide("b_judge", f"Complaint type: {complaint_type}\nDescriptor: {descriptor}", {"mismatch": Q_MISMATCH})
    return rec["answers"]["mismatch"], rec


def judge_text(status: str, text: str) -> tuple[dict, dict]:
    """Contradiction and personal data in one call: the text is billed once."""
    rec = llm.decide("b_judge", f"Status: {status}\nResolution text: {text}", {"contradiction": Q_CONTRADICT, "personal": Q_PERSONAL})
    return rec["answers"], rec
