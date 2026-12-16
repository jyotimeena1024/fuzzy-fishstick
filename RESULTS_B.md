# Project B results: data-quality checks

Every number here is filled in by `python run_all.py` from [results.json](results.json). Edit [templates/RESULTS_B.md](templates/RESULTS_B.md), not this file.

**Decision: rules on every row, statistics for null spikes and mismatched descriptors, and an LLM only for resolution texts never seen before.** On 1,710,236 real rows (July to December 2023) that took 132 LLM calls and $0.0035. The LLM raises detection of contradictions from 52% to 100%.

## Real issues in the raw data

All 3,224,723 requests created in 2023, before any injection:

| Issue in the raw data | Rows | Share | Example | Where |
| --- | --- | --- | --- | --- |
| Broken characters in the resolution text | 75,826 | 2.35% | "rtment of Transportation\xe2\x80\x99s website. Ple" | 9 templates |
| Status Closed, text says the complaint is still open | 69,289 | 2.15% | #56412505: "... another tenant for a building-wide condition. The original complaint is still open" | HPD 69,289 |
| Closed in the same second it was created | 62,611 | 1.94% | #56412696: both 2023-01-01T22:26:23 | DOHMH 30,942, DOB 12,651, DOT 12,324. Drags down average resolution time |
| No coordinates | 48,579 | 1.51% | #56408061 (DOT) | DOT 26,635, NYPD 9,614, DSNY 7,535 |
| No resolution text | 45,855 | 1.42% | #56412534 (DSNY) | HPD 13,612, EDC 13,600, DSNY 6,584 |
| No descriptor | 39,318 | 1.22% | #56412729: Homeless Person Assistance | DHS 39,317, DEP 1 |
| No ZIP code | 38,520 | 1.19% | #56408061 (DOT) | DHS 12,303, DOT 9,472, NYPD 9,222 |
| One complaint type spelled in two cases | 35,292 | 1.09% | "Elevator" and "ELEVATOR" | 13 types split in any GROUP BY; minority spelling counted |
| Status Closed but no closed date | 20,251 | 0.63% | #56686328 (DSNY) | DHS 20,137, DOT 103, DSNY 11 |
| Same request filed again: every field equal except the key | 20,111 | 0.62% | #56411233: Traffic Signal Condition, DOT | HPD 18,239, DEP 1,108, DOT 583 |
| Closed date present but status is not Closed | 6,875 | 0.21% | #56420192: Open, closed 2023-01-02 | DOT 3,935, DOB 1,482, DSNY 1,312 |
| Borough "Unspecified" | 5,994 | 0.19% | #56414169 (DOT, Ferry Complaint) | NYPD 2,409, DOT 1,433, DSNY 748 |
| Closed before it was created | 4,313 | 0.13% | #56426495: created 2023-01-03T09:34, closed 2022-12-30T09:34 | DOT 3,837, HPD 319, NYPD 104 |
| Status is "Unspecified" | 1,414 | 0.04% | #56421800 (DSNY) | DSNY 1,310, DPR 44, NYPD 20 |
| Status not closed, text says the work is done | 402 | 0.01% | #56434801 is Pending: "The Department of Transportation inspected this complaint and repaired the problem." | DOT 401, DSNY 1 |
| Placeholder ZIP (12345, N/A, na) | 49 | 0.00% | #56581119: "12345" |  |
| ZIP does not belong to the borough | 30 | 0.00% | #56467342: 11370 in BRONX | Marble Hill (10463, Manhattan) is legitimate and excluded |

The most misleading for a dashboard are the requests marked Closed whose own text says they are still open, and the ones closed in the second they were created. Both make the city look faster than it is. Some are agency conventions rather than errors; we flag them and do not change them.

## How detection was measured

Detectors learn from January to June. Tests use 20 batches of 5,000 consecutive rows from July to December, with the documented defects above that detectors look for removed, so finding a real one is not counted as a false alarm. The injector adds each problem at 1% of rows (whole-column problems hit the whole batch; the null spike hits one agency). All 12 problems are scored separately.

## Detection and false alarms

Each cell is **share caught / false alarms per 100,000 clean rows**.

| Problem | Rules | Statistics / ML | LLM, general review | LLM, narrow yes/no |
| --- | --- | --- | --- | --- |
| Missing or renamed column | 100% / 0 | 100% / 0 | 100% / 0 | not needed |
| Column type changes | 100% / 0 | 100% / 0 | 0% / 0 | not needed |
| Date format switches | 100% / 0 | 100% / 0 | 100% / 0 | not needed |
| Latitude and longitude swapped | 100% / 0 | 100% / 0 | 100% / 0 | not needed |
| Exact duplicate | 100% / 0 | 100% / 0 | 42% / 0 | not needed |
| Near duplicate | 94% / 230 | 91% / 203 | 25% / 0 | not needed |
| Null spike for one agency | 30% / 5% of batches | 95% / 5% of batches | 0% / 0 | not needed |
| Closed before created | 100% / 0 | 99% / 0 | 83% / 129 | not needed |
| ZIP not in borough | 100% / 0 | 100% / 0 | 42% / 129 | not needed |
| Descriptor does not fit complaint | 100% / 1,350 | 87% / 0 | 0% / 0 | 89% / 17,334 |
| Resolution contradicts status | 51% / 6 | 26% / 70 | 50% / 65 | 100% / 956 |
| Personal data in free text | 92% / 10 | 100% / 1,383 | 75% / 0 | 88% / 0 |

- **Rules** for descriptor mismatch means "this pair was never seen before". It catches everything but also flags every legitimate new pair. Contradiction rules know only the wordings found while profiling: 100% of those, 0% of new wordings.
- **General review** is one prompt asking for all 12 problems on a 30-row sample (Gemini 3.5 Flash-Lite). It is measured on only 56 calls: 12 bad rows or 4 batches per problem, and 1,548 clean rows. Treat its rates as rough. In a real batch it would also miss anything outside the sample.
- **Narrow yes/no** asks Gemini Decision 2 one question about one distinct value. It reads well but has a high false-alarm rate if asked about everything, because some common values are judged wrongly: 77 of 1,005 clean pairs. It also finds only 59% of phone numbers, which a regex does better.
- Statistics miss "closed before created" at DOT because the training months already contain that fault. A detector that learns from bad data learns the bad data.

## Cost, speed and clarity

One laptop core. Clarity counts what an alert states: the column, the value found, and what was expected (0 to 3). For LLM review we check for the column, a quoted value and a full sentence.

| Problem | Rules rows/s | Stats rows/s | Rules $/M rows | Stats $/M rows | Clarity: rules | Clarity: stats | Clarity: LLM review |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Missing or renamed column | over 100M | over 100M | under $0.0001 | under $0.0001 | 3.0 | 3.0 | no row alerts |
| Column type changes | 18.92M | 28.95M | under $0.0001 | under $0.0001 | 3.0 | 3.0 | no row alerts |
| Date format switches | 2.85M | 0.12M | under $0.0001 | $0.00012 | 3.0 | 3.0 | 3.0 |
| Latitude and longitude swapped | over 100M | 72.18M | under $0.0001 | under $0.0001 | 3.0 | 3.0 | 2.7 |
| Exact duplicate | 0.94M | 0.14M | under $0.0001 | $0.0001 | 3.0 | 2.0 | 2.8 |
| Near duplicate | 0.11M | 0.28M | $0.00013 | under $0.0001 | 3.0 | 2.0 | 3.0 |
| Null spike for one agency | 50.90M | 4.12M | under $0.0001 | under $0.0001 | 3.0 | 3.0 | no row alerts |
| Closed before created | 1.27M | 1.09M | under $0.0001 | under $0.0001 | 3.0 | 3.0 | 3.0 |
| ZIP not in borough | 3.70M | 0.49M | under $0.0001 | under $0.0001 | 3.0 | 3.0 | 3.0 |
| Descriptor does not fit complaint | 0.40M | 0.40M | under $0.0001 | under $0.0001 | 3.0 | 3.0 | no row alerts |
| Resolution contradicts status | 0.34M | 0.41M | under $0.0001 | under $0.0001 | 3.0 | 3.0 | 3.0 |
| Personal data in free text | 3.63M | 7.73M | under $0.0001 | under $0.0001 | 3.0 | 3.0 | 2.0 |

LLM general review costs $76 per million rows for every problem together, at 14 rows a second per connection. The narrow judge costs $12 to $27 per million **calls**, with a median of 0.6 s each, not counting retries when the model was busy. Rule and statistics costs assume $0.05 per CPU-hour.

## The hybrid pipeline, end to end

Rules run on every row. Statistics compare null rates per agency and look for common complaint types and descriptors that never occur together. A resolution text that has not been seen before goes once to the narrow judge, and the verdict is remembered.

| Problem | Caught without LLM | Caught by the hybrid | Count | False rows per 100,000 |
| --- | --- | --- | --- | --- |
| Missing or renamed column | 100.0% | 100.0% | 5/5 | 0 |
| Column type changes | 100.0% | 100.0% | 5/5 | 0 |
| Date format switches | 100.0% | 100.0% | 13,028/13,028 | 0 |
| Latitude and longitude swapped | 100.0% | 100.0% | 250/250 | 0 |
| Exact duplicate | 100.0% | 100.0% | 250/250 | 0 |
| Near duplicate | 95.2% | 95.2% | 238/250 | 230 |
| Null spike for one agency | 100.0% | 100.0% | 5/5 | 0 |
| Closed before created | 100.0% | 100.0% | 250/250 | 0 |
| ZIP not in borough | 100.0% | 100.0% | 250/250 | 0 |
| Descriptor does not fit complaint | 89.2% | 89.2% | 223/250 | 0 |
| Resolution contradicts status | 52.0% | 100.0% | 250/250 | 8 |
| Personal data in free text | 94.0% | 100.0% | 250/250 | 10 |

- **False alarms:** 248 rows per 100,000, about 12 per 5,000-row batch. 100% of clean batches get at least one alert, nearly all near duplicates. So near duplicates belong in a daily summary, not a page. Some may be genuine repeats that we had no way to confirm.
- **Cost with problems injected:** 269 LLM calls and $0.0072 for 300,500 rows. Clean rows: 25 calls and $0.00068 for 100,000.
- **Real use:** the raw July to December feed needed 132 calls, or $0.0021 per million rows. It flagged 35,169 contradictions, 15,306 near duplicates and 1,037 closed before created. These are flags, not confirmed errors.
- **Why so few calls:** the year has only 794 different resolution texts. The second half brought 132 new status and text pairs.
- **Why descriptors do not use the LLM:** letting it judge unseen pairs caught 89% against 87% for statistics, which raised 0 false alarms. A few extra points did not justify the calls and false alarms. Statistics ignore brand-new descriptors, and our injector only swaps existing ones, so mistakes with new wording would be missed.
- **Blind spot:** anything in the January to June reference counts as known. We screened it with rules, not with the LLM.

## Scale design: 50 million rows a day, 120 customers

| At 50 million rows a day | Projection | Basis |
| --- | --- | --- |
| Average load | 579 rows/s | 50 million / 86,400 s |
| Compute | 0.26 core-hours, under $1.00 a day | measured 54,227 rows/s on one core |
| LLM, text as repetitive as NYC 311 | $0.10 a day | measured 77 calls per million rows |
| LLM, 1% of rows have new text | $13 a day | 500,000 calls at the measured price |
| LLM, every row has new text | $1,315 a day | 50 million calls; no longer sensible |
| General LLM review of every row | $3,814 a day | measured cost per row, 30 rows a call |

**Latency.** A 5,000-row batch takes 0.11 s of rules and statistics. Each new value adds about 0.6 s if asked one at a time, so release the batch on the rule result and let LLM verdicts follow within a minute or so. These are projections from one laptop and one dataset; we did not test storage, networking or 120 real feeds.

**The number that decides LLM cost is how often text repeats, not how many rows there are.** A customer whose free text is written by hand looks like the last LLM rows, not the first. Give each customer a daily call budget. Beyond it, judge a random sample and report how much was not checked.

What would change:

| Choice | Now | At 120 customers | Why |
| --- | --- | --- | --- |
| Schema checks | one hand-written schema | one versioned contract per customer, drafted from their data and approved by a person | schemas differ; these checks are free and caught every injected case |
| Business rules | ZIP and borough, dates, coordinates | a small library of rule types set up per customer | the code stays the same and only settings differ; an LLM may suggest settings, as in Project A option C, but a person approves them |
| Statistics | fitted on 6 months | fitted per customer, refreshed on approved data only | learned checks copied a fault already in the history; new customers start with rules only |
| Near duplicates | sort within a batch | partition by customer and place, with a time window across batches | 230 false rows per 100,000 would be 115,000 a day; needs a per-customer threshold |
| LLM verdicts | a dictionary in memory | a shared store keyed by customer, question version and value | repeats stay free; customers never see each other's text |
| Personal data | regex, then LLM | mask regex hits before any LLM call | customer contracts may not allow sending personal data out; also use the paid tier, because Google may use free-tier inputs to improve its products |
| Alerts | one per finding | grouped by cause, with severity per customer | every clean batch had at least one alert; people would stop reading them |
