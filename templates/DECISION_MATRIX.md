# Decision matrix

One row per component. Numbers come from [RESULTS_A.md](RESULTS_A.md) and [RESULTS_B.md](RESULTS_B.md) and are filled in by `python run_all.py`. "False" means rows wrongly flagged per 100,000 clean rows.

## Project A: income tax

{{table(['Component', 'Choice', 'Measurement that decides it', 'What we give up'], [
['Understand the message', '**LLM**', f"{A['parser']['right']}/50 right, {A['parser']['silent']} silent mistakes; regex {A['regex_parser']['right']}/50 with {A['regex_parser']['silent']} silent", f"{A['parser']['p50_s']:.1f} s and {usd(A['parser']['usd_per_1000'])} per 1,000 requests; needs a form as fallback"],
['Check quotes, convert amounts, decide what to ask', '**Rule**', f"asked correctly on {A['parser']['asked_right']}/26 incomplete or contradictory messages", 'a new kind of ambiguity needs new code'],
['Compute tax', '**Rule**', f"{ratio(A['engine']['2025-26'])} exact against {ratio(A['query']['2025-26'])} for the LLM, which never gave one answer ten times in a row on our 5 hard cases" if all(v['distinct_answers'] > 1 for v in A['repeats'].values()) else f"{ratio(A['engine']['2025-26'])} exact against {ratio(A['query']['2025-26'])} for the LLM", 'someone must enter each year\'s numbers'],
['Recommend a regime', '**Rule**', 'compares two exact totals; same answer every time', 'nothing'],
['Cite the clause for each line', '**Rule**', f"all lines add up; LLM {ratio(A['query']['2025-26'], 'traced')}", 'wording is fixed'],
['Independent check of each year\'s rules', '**Hybrid** (LLM writes, code runs, person reviews)', f"{sum(t.get('silent') == 0 and not t.get('refused') for ts in A['compile_trials'].values() for t in ts)} of {sum(len(ts) for ts in A['compile_trials'].values())} raw attempts were perfect and none was silently wrong; {A['cross_check']['2025-26']} disagreements with our engine in 20,000 people", 'shares any mistake in the rule text'],
['Approve a law change', '**Rule** plus a person', f"official suite caught {len(A['partial'])}/{len(A['partial'])} half-finished updates; load-time checks {sum(x['refused_at_load'] for x in A['partial'])}/{len(A['partial'])}", 'must wait for the official calculator']])}}

## Project B: data quality

{{table(['Check', 'Choice', 'Measurement that decides it', 'What we give up'], [
['Missing or renamed column', '**Rule**', f"caught {pct(B['detectors']['rules']['schema_change']['detection'])}, false {n(B['detectors']['rules']['schema_change']['false_rows_per_100k'])}", 'each customer needs a declared schema'],
['Column type', '**Rule**', f"{pct(B['detectors']['rules']['type_change']['detection'])} against {pct(B['review']['by_problem']['type_change']['detection'])} for LLM review", 'same'],
['Date format', '**Rule**', f"{pct(B['detectors']['rules']['date_format_switch']['detection'])}, false {n(B['detectors']['rules']['date_format_switch']['false_rows_per_100k'])}; statistics tie but explain less directly", 'accepts one declared format only'],
['Latitude and longitude swapped', '**Rule**', f"{pct(B['detectors']['rules']['lat_lon_swapped']['detection'])}, false {n(B['detectors']['rules']['lat_lon_swapped']['false_rows_per_100k'])}", 'a bounding box per customer'],
['Exact duplicate', '**Rule**', f"{pct(B['detectors']['rules']['exact_duplicate']['detection'])} against {pct(B['review']['by_problem']['exact_duplicate']['detection'])} for LLM review", 'only within a batch'],
['Near duplicate', '**Rule**', f"{pct(B['detectors']['rules']['near_duplicate']['detection'], 1)}, false {n(B['detectors']['rules']['near_duplicate']['false_rows_per_100k'])}; ML {pct(B['detectors']['stats']['near_duplicate']['detection'], 1)}, false {n(B['detectors']['stats']['near_duplicate']['false_rows_per_100k'])}. About equal, so the one that can be read wins", 'the noisiest check we ship'],
['Null spike', '**Statistical**', f"{pct(B['detectors']['stats']['null_spike']['detection'])} against {pct(B['detectors']['rules']['null_spike']['detection'])} for a fixed limit and {pct(B['review']['by_problem']['null_spike']['detection'])} for LLM review", 'needs history for each agency'],
['Closed before created', '**Rule**', f"{pct(B['detectors']['rules']['closed_before_created']['detection'])}; statistics {pct(B['detectors']['stats']['closed_before_created']['detection'], 1)} because the history has the same fault", 'nothing'],
['ZIP not in borough', '**Rule**', f"{pct(B['detectors']['rules']['zip_borough_mismatch']['detection'])}, false {n(B['detectors']['rules']['zip_borough_mismatch']['false_rows_per_100k'])}", 'a lookup list to maintain'],
['Descriptor does not fit complaint', '**Statistical**', f"{pct(B['pipeline']['by_problem']['complaint_descriptor_mismatch']['detection'])}, false {n(B['pipeline']['by_problem']['complaint_descriptor_mismatch']['false_rows_per_100k'])}, no LLM cost. Allow-list: {pct(B['detectors']['rules']['complaint_descriptor_mismatch']['detection'])}, false {n(B['detectors']['rules']['complaint_descriptor_mismatch']['false_rows_per_100k'])}. LLM on every pair: {pct(B['judge']['complaint_descriptor_mismatch']['detection'])}, false {n(B['judge']['complaint_descriptor_mismatch']['false_rows_per_100k'])}", 'misses some rare pairs and every brand-new descriptor'],
['Resolution contradicts status', '**Hybrid** (known wordings, then LLM on new text)', f"{pct(B['pipeline']['by_problem']['resolution_contradicts_status']['detection'])}, false {n(B['pipeline']['by_problem']['resolution_contradicts_status']['false_rows_per_100k'])}. Rules alone: {pct(B['detectors']['rules']['resolution_contradicts_status']['detection'])}, and {pct(B['detectors']['rules']['resolution_contradicts_status']['by_kind']['new wording'])} on new wordings", 'the clearest win for an LLM; its verdict is stored, so it repeats'],
['Personal data', '**Hybrid** (regex, then LLM on new text)', f"{pct(B['pipeline']['by_problem']['personal_data']['detection'])}, false {n(B['pipeline']['by_problem']['personal_data']['false_rows_per_100k'])}. Regex alone {pct(B['detectors']['rules']['personal_data']['detection'], 1)} (misses names); LLM alone {pct(B['judge']['personal_data']['detection'])} (misses phones)", 'text reaches an LLM provider unless regex hits are masked first'],
['General LLM review of samples', '**Not used**', f"{usd(B['review']['usd_per_million_rows'])} per million rows against {usd(B['replay']['usd_per_million_rows'])} for the pipeline\'s LLM calls, and worse on most checks", 'may help when exploring a new customer\'s data']])}}

## Trade-offs in one place

| | Rules | Statistics / ML | LLM |
|---|---|---|---|
| Same input, same answer | always | always, once fitted | not guaranteed; we store each verdict |
| Audit | points to a clause or a limit | points to a score or a past rate | a probability or a sentence |
| Upkeep | a person edits numbers or lists | refit on clean history | recheck after every model change |
| Typical failure | misses what nobody wrote down | learns the faults in its history | plausible and wrong |
