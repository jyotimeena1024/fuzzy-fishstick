# Decision matrix

One row per component. Numbers come from [RESULTS_A.md](RESULTS_A.md) and [RESULTS_B.md](RESULTS_B.md) and are filled in by `python run_all.py`. "False" means rows wrongly flagged per 100,000 clean rows.

## Project A: income tax

| Component | Choice | Measurement that decides it | What we give up |
| --- | --- | --- | --- |
| Understand the message | **LLM** | 50/50 right, 0 silent mistakes; regex 33/50 with 8 silent | 2.4 s and $0.69 per 1,000 requests; needs a form as fallback |
| Check quotes, convert amounts, decide what to ask | **Rule** | asked correctly on 26/26 incomplete or contradictory messages | a new kind of ambiguity needs new code |
| Compute tax | **Rule** | 494/494 (100%) exact against 66/120 (55.0%) for the LLM, which never gave one answer ten times in a row on our 5 hard cases | someone must enter each year's numbers |
| Recommend a regime | **Rule** | compares two exact totals; same answer every time | nothing |
| Cite the clause for each line | **Rule** | all lines add up; LLM 99/120 (82.5%) | wording is fixed |
| Independent check of each year's rules | **Hybrid** (LLM writes, code runs, person reviews) | 5 of 6 raw attempts were perfect and none was silently wrong; 0 disagreements with our engine in 20,000 people | shares any mistake in the rule text |
| Approve a law change | **Rule** plus a person | official suite caught 6/6 half-finished updates; load-time checks 3/6 | must wait for the official calculator |

## Project B: data quality

| Check | Choice | Measurement that decides it | What we give up |
| --- | --- | --- | --- |
| Missing or renamed column | **Rule** | caught 100%, false 0 | each customer needs a declared schema |
| Column type | **Rule** | 100% against 0% for LLM review | same |
| Date format | **Rule** | 100%, false 0; statistics tie but explain less directly | accepts one declared format only |
| Latitude and longitude swapped | **Rule** | 100%, false 0 | a bounding box per customer |
| Exact duplicate | **Rule** | 100% against 42% for LLM review | only within a batch |
| Near duplicate | **Rule** | 94.0%, false 230; ML 91.4%, false 203. About equal, so the one that can be read wins | the noisiest check we ship |
| Null spike | **Statistical** | 95% against 30% for a fixed limit and 0% for LLM review | needs history for each agency |
| Closed before created | **Rule** | 100%; statistics 99.1% because the history has the same fault | nothing |
| ZIP not in borough | **Rule** | 100%, false 0 | a lookup list to maintain |
| Descriptor does not fit complaint | **Statistical** | 89%, false 0, no LLM cost. Allow-list: 100%, false 1,350. LLM on every pair: 89%, false 17,334 | misses some rare pairs and every brand-new descriptor |
| Resolution contradicts status | **Hybrid** (known wordings, then LLM on new text) | 100%, false 8. Rules alone: 51%, and 0% on new wordings | the clearest win for an LLM; its verdict is stored, so it repeats |
| Personal data | **Hybrid** (regex, then LLM on new text) | 100%, false 10. Regex alone 91.7% (misses names); LLM alone 88% (misses phones) | text reaches an LLM provider unless regex hits are masked first |
| General LLM review of samples | **Not used** | $76 per million rows against $0.0021 for the pipeline's LLM calls, and worse on most checks | may help when exploring a new customer's data |

## Trade-offs in one place

| | Rules | Statistics / ML | LLM |
|---|---|---|---|
| Same input, same answer | always | always, once fitted | not guaranteed; we store each verdict |
| Audit | points to a clause or a limit | points to a score or a past rate | a probability or a sentence |
| Upkeep | a person edits numbers or lists | refit on clean history | recheck after every model change |
| Typical failure | misses what nobody wrote down | learns the faults in its history | plausible and wrong |
