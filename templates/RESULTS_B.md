# Project B results: data-quality checks

Every number here is filled in by `python run_all.py` from [results.json](results.json). Edit [templates/RESULTS_B.md](templates/RESULTS_B.md), not this file.

**Decision: rules on every row, statistics for null spikes and mismatched descriptors, and an LLM only for resolution texts never seen before.** On {{n(B['replay']['rows'])}} real rows (July to December 2023) that took {{B['replay']['llm_calls']}} LLM calls and {{usd(B['replay']['usd'])}}. The LLM raises detection of contradictions from {{pct(B['pipeline_no_llm']['by_problem']['resolution_contradicts_status']['detection'])}} to {{pct(B['pipeline']['by_problem']['resolution_contradicts_status']['detection'])}}.

## Real issues in the raw data

All {{n(B['rows'])}} requests created in 2023, before any injection:

{{issues_table(B)}}

The most misleading for a dashboard are the requests marked Closed whose own text says they are still open, and the ones closed in the second they were created. Both make the city look faster than it is. Some are agency conventions rather than errors; we flag them and do not change them.

## How detection was measured

Detectors learn from January to June. Tests use 20 batches of 5,000 consecutive rows from July to December, with the documented defects above that detectors look for removed, so finding a real one is not counted as a false alarm. The injector adds each problem at 1% of rows (whole-column problems hit the whole batch; the null spike hits one agency). All 12 problems are scored separately.

## Detection and false alarms

Each cell is **share caught / false alarms per 100,000 clean rows**.

{{detector_table(B)}}

- **Rules** for descriptor mismatch means "this pair was never seen before". It catches everything but also flags every legitimate new pair. Contradiction rules know only the wordings found while profiling: {{pct(B['detectors']['rules']['resolution_contradicts_status']['by_kind']['known wording'])}} of those, {{pct(B['detectors']['rules']['resolution_contradicts_status']['by_kind']['new wording'])}} of new wordings.
- **General review** is one prompt asking for all 12 problems on a 30-row sample (Gemini 3.5 Flash-Lite). It is measured on only {{B['review']['calls']}} calls: 12 bad rows or 4 batches per problem, and {{n(B['review']['clean_rows'])}} clean rows. Treat its rates as rough. In a real batch it would also miss anything outside the sample.
- **Narrow yes/no** asks Gemini Decision 2 one question about one distinct value. It reads well but has a high false-alarm rate if asked about everything, because some common values are judged wrongly: {{B['judge']['complaint_descriptor_mismatch']['clean_values_flagged']}} of {{n(B['judge']['complaint_descriptor_mismatch']['clean_values'])}} clean pairs. It also finds only {{pct(B['judge']['personal_data']['by_kind']['phone'])}} of phone numbers, which a regex does better.
- Statistics miss "closed before created" at DOT because the training months already contain that fault. A detector that learns from bad data learns the bad data.

## Cost, speed and clarity

One laptop core. Clarity counts what an alert states: the column, the value found, and what was expected (0 to 3). For LLM review we check for the column, a quoted value and a full sentence.

{{speed_table(B)}}

LLM general review costs {{usd(B['review']['usd_per_million_rows'])}} per million rows for every problem together, at {{f"{B['review']['rows_per_s']:.0f}"}} rows a second per connection. The narrow judge costs {{usd(B['judge']['complaint_descriptor_mismatch']['usd_per_call']*1e6)}} to {{usd(B['judge']['personal_data']['usd_per_call']*1e6)}} per million **calls**, with a median of {{f"{B['judge']['personal_data']['p50_s']:.1f}"}} s each, not counting retries when the model was busy. Rule and statistics costs assume ${{R['cpu_usd_per_hour']}} per CPU-hour.

## The hybrid pipeline, end to end

Rules run on every row. Statistics compare null rates per agency and look for common complaint types and descriptors that never occur together. A resolution text that has not been seen before goes once to the narrow judge, and the verdict is remembered.

{{pipeline_table(B)}}

- **False alarms:** {{n(B['pipeline']['any_false_rows_per_100k'])}} rows per 100,000, about {{n(B['pipeline']['any_false_rows_per_100k']/20)}} per 5,000-row batch. {{pct(B['pipeline']['clean_batches_with_alert'])}} of clean batches get at least one alert, nearly all near duplicates. So near duplicates belong in a daily summary, not a page. Some may be genuine repeats that we had no way to confirm.
- **Cost with problems injected:** {{B['pipeline']['injected_calls']}} LLM calls and {{usd(B['pipeline']['injected_usd'])}} for {{n(B['pipeline']['injected_rows'])}} rows. Clean rows: {{B['pipeline']['clean_calls']}} calls and {{usd(B['pipeline']['clean_usd'])}} for {{n(B['pipeline']['clean_rows'])}}.
- **Real use:** the raw July to December feed needed {{B['replay']['llm_calls']}} calls, or {{usd(B['replay']['usd_per_million_rows'])}} per million rows. It flagged {{n(B['replay']['flagged']['resolution_contradicts_status'])}} contradictions, {{n(B['replay']['flagged']['near_duplicate'])}} near duplicates and {{n(B['replay']['flagged']['closed_before_created'])}} closed before created. These are flags, not confirmed errors.
- **Why so few calls:** the year has only {{n(B['cardinality']['distinct_resolution_texts'])}} different resolution texts. The second half brought {{B['cardinality']['new_status_text_pairs_in_second_half']}} new status and text pairs.
- **Why descriptors do not use the LLM:** letting it judge unseen pairs caught {{pct(B['judge']['complaint_descriptor_mismatch']['detection'])}} against {{pct(B['detectors']['stats']['complaint_descriptor_mismatch']['detection'])}} for statistics, which raised {{n(B['detectors']['stats']['complaint_descriptor_mismatch']['false_rows_per_100k'])}} false alarms. A few extra points did not justify the calls and false alarms. Statistics ignore brand-new descriptors, and our injector only swaps existing ones, so mistakes with new wording would be missed.
- **Blind spot:** anything in the January to June reference counts as known. We screened it with rules, not with the LLM.

## Scale design: 50 million rows a day, 120 customers

{{table(['At 50 million rows a day', 'Projection', 'Basis'], [
['Average load', f"{n(per_day(B)['avg_rows_s'])} rows/s", '50 million / 86,400 s'],
['Compute', f"{per_day(B)['core_hours']:.2f} core-hours, under {usd(1)} a day", f"measured {n(B['pipeline_speed']['rows_per_s'])} rows/s on one core"],
['LLM, text as repetitive as NYC 311', usd(per_day(B)['llm_repetitive']) + ' a day', f"measured {per_day(B)['calls_per_million']:.0f} calls per million rows"],
['LLM, 1% of rows have new text', usd(per_day(B)['llm_1pct_new']) + ' a day', '500,000 calls at the measured price'],
['LLM, every row has new text', usd(per_day(B)['llm_every_row']) + ' a day', '50 million calls; no longer sensible'],
['General LLM review of every row', usd(per_day(B)['review_every_row']) + ' a day', 'measured cost per row, 30 rows a call']])}}

**Latency.** A 5,000-row batch takes {{f"{B['pipeline_speed']['batch_s']:.2f}"}} s of rules and statistics. Each new value adds about {{f"{B['judge']['resolution_contradicts_status']['p50_s']:.1f}"}} s if asked one at a time, so release the batch on the rule result and let LLM verdicts follow within a minute or so. These are projections from one laptop and one dataset; we did not test storage, networking or 120 real feeds.

**The number that decides LLM cost is how often text repeats, not how many rows there are.** A customer whose free text is written by hand looks like the last LLM rows, not the first. Give each customer a daily call budget. Beyond it, judge a random sample and report how much was not checked.

What would change:

{{table(['Choice', 'Now', 'At 120 customers', 'Why'], [
['Schema checks', 'one hand-written schema', 'one versioned contract per customer, drafted from their data and approved by a person', 'schemas differ; these checks are free and caught every injected case'],
['Business rules', 'ZIP and borough, dates, coordinates', 'a small library of rule types set up per customer', 'the code stays the same and only settings differ; an LLM may suggest settings, as in Project A option C, but a person approves them'],
['Statistics', 'fitted on 6 months', 'fitted per customer, refreshed on approved data only', f"learned checks copied a fault already in the history; new customers start with rules only"],
['Near duplicates', 'sort within a batch', 'partition by customer and place, with a time window across batches', f"{n(B['pipeline']['by_problem']['near_duplicate']['false_rows_per_100k'])} false rows per 100,000 would be {n(B['pipeline']['by_problem']['near_duplicate']['false_rows_per_100k']*500)} a day; needs a per-customer threshold"],
['LLM verdicts', 'a dictionary in memory', 'a shared store keyed by customer, question version and value', 'repeats stay free; customers never see each other\'s text'],
['Personal data', 'regex, then LLM', 'mask regex hits before any LLM call', 'customer contracts may not allow sending personal data out; also use the paid tier, because Google may use free-tier inputs to improve its products'],
['Alerts', 'one per finding', 'grouped by cause, with severity per customer', 'every clean batch had at least one alert; people would stop reading them']])}}
