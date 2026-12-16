# Project A results: income-tax engine

Every number here is filled in by `python run_all.py` from [results.json](results.json). Edit [templates/RESULTS_A.md](templates/RESULTS_A.md), not this file.

**Decision: rules compute the tax, an LLM only reads the user's message.** Hand-coded rules matched all {{n(A['engine']['2024-25']['checked'])}} official totals in both years. Letting the LLM compute the tax got {{pct(A['query']['2024-25']['correct']/A['query']['2024-25']['checked'])}} right, and every wrong answer looked like a normal answer.

## What the answers were checked against

{{A['cases']}} test cases × 2 regimes × 2 years. The expected tax for **all** of them, not just 30, comes from the Income Tax Department's [own calculator](https://eportal.incometax.gov.in/iec/foservices/#/TaxCalc/calculator). HRA exemptions were checked against the Department's [HRA calculator](https://www.incometaxindia.gov.in/house-rent-allowance-calculator) on {{A['hra_checked']}} cases. Cases sit on, just below and just above each slab, rebate, surcharge, deduction-cap and age threshold.

Two limits on that source: the tax calculator rejects deductions above their cap, so for over-cap inputs our code's capped amount was entered. And it drops paise without the ₹10 rounding in sections 288A and 288B, so a filed return can differ by a few rupees. We match the calculator, as the brief asks.

## Comparison (FY 2024-25)

{{table(['', 'A. Hand-coded rules', 'B. LLM at query time', 'C. LLM-compiled rules'], [
['Rupee-exact totals', ratio(A['engine']['2024-25']), ratio(A['query']['2024-25']), ratio(A['compiled']['2024-25'])],
['Wrong with no error (silent)', A['engine']['2024-25']['silent'], A['query']['2024-25']['silent'], A['compiled']['2024-25']['silent']],
['Same answer 10 times out of 10', 'yes, 5 of 5 cases', f"{sum(v['distinct_answers']==1 for v in A['repeats'].values())} of {len(A['repeats'])} cases", 'yes, 5 of 5 cases'],
['Latency', f"{A['engine']['2024-25']['latency_us']:.0f} µs", f"median {A['query']['2024-25']['p50_s']:.1f} s, 95th percentile {A['query']['2024-25']['p95_s']:.1f} s", f"{A['compiled']['2024-25']['latency_us']:.0f} µs"],
['Cost per 1,000 requests', usd(A['engine']['2024-25']['usd_per_1000']), usd(A['query']['2024-25']['usd_per_1000']), usd(A['compiled']['2024-25']['usd_per_1000']) + ' to run, plus ' + usd(A['compile_trials']['2024-25'][0]['usd']) + ' once per year to compile'],
['Tax lines cite a clause and add up to the total', 'all', ratio(A['query']['2024-25'], 'traced'), 'all'],
['FY 2025-26 rupee-exact totals', ratio(A['engine']['2025-26']), ratio(A['query']['2025-26']), ratio(A['compiled']['2025-26'])]])}}

- **B was measured on {{A['query']['2024-25']['requests']}} cases per year**, spread evenly over the suite, with Gemini 3.5 Flash-Lite at low thinking. The larger 3.8 Flash ran out of free quota after about 20 calls a day, so its accuracy was **not** measured; it may do better. Latencies cover successful calls only; "model busy" errors and retries come on top. B got both regimes right for {{A['query']['2024-25']['both_right']}} of {{A['query']['2024-25']['requests']}} people; only {{A['query']['2024-25']['within_1pct']}} of its {{A['query']['2024-25']['silent']}} wrong totals were within 1%.
- More thinking: on the same 20 cases, high thinking got {{ratio(A['query_high'])}} against {{ratio(A['query_low_same_20'])}} at low, at {{usd(A['query_high']['usd_per_1000'])}} per 1,000 and a median of {{f"{A['query_high']['p50_s']:.1f}"}} s.
- For B, "traced" only means the cited lines add up. A traced answer can still be wrong.
- Rule costs assume ${{R['cpu_usd_per_hour']}} per CPU-hour (our assumption). LLM costs use [Gemini's paid prices](https://ai.google.dev/gemini-api/docs/pricing) read on 17 Dec 2026, though the runs used the free tier.

Repeating the same question to B ten times, at temperature 0:

{{repeat_table(A)}}

These five cases were picked for being hard (rebate relief, surcharge relief, HRA, age 80), so they show instability rather than average accuracy.

C, straight from the LLM and before any review. FY 2024-25 used Gemini 4 Hydrogen; its free quota then ran out, so FY 2025-26 used Gemini 3.6 Flash, both at high thinking. A refused attempt used something the sandbox does not allow, which is a visible failure:

{{compile_table(A)}}

A and C were also compared on 20,000 random people per year, with no official answers needed: {{A['cross_check']['2024-25']}} disagreements for FY 2024-25 and {{A['cross_check']['2025-26']}} for FY 2025-26.

## Plain-language input (50 descriptions)

{{table(['', 'LLM reads, code checks', 'Regex only'], [
['Right outcome', f"{A['parser']['right']}/50", f"{A['regex_parser']['right']}/50"],
['Complete messages parsed exactly (24)', A['parser'].get('exact', 0), A['regex_parser'].get('exact', 0)],
['Asked the right question when needed (26)', A['parser'].get('asked_right', 0), A['regex_parser'].get('asked_right', 0)],
['Guessed or misread silently', A['parser']['silent'], A['regex_parser']['silent']],
['Median latency and cost per 1,000', f"{A['parser']['p50_s']:.1f} s, {usd(A['parser']['usd_per_1000'])}", 'under 1 ms, about $0']])}}

The LLM must quote the words behind each fact. Code then converts "18.5 lakh" or "dhai lakh mahina" to rupees and decides what to ask, so a figure that is not in the message becomes a question, not a guess. **Read 50/50 with care:** the descriptions and the prompt were written in the same project, and the prompt was tuned while looking at them. Expect real users to do worse.

## Task 5 change log: FY 2024-25 to FY 2025-26

What changed in the law: new-regime slabs, rebate limit ₹7 lakh to ₹12 lakh, rebate cap ₹25,000 to ₹60,000. Tax for {{A['stale']['silently_wrong']}} of {{A['stale']['checked']}} test totals changed. Old-regime amounts did not.

{{table(['', 'A. Hand-coded', 'B. LLM at query time', 'C. LLM-compiled'], [
['What was edited', 'one JSON file of numbers, no code', 'the rule text', 'the same rule text, then recompile and review'],
['Time taken', f"{A['times']['A_edit_rules_json_and_run_tests_s']} s to edit and run the official suite", f"{A['times']['B_and_C_edit_rule_text_s']} s to edit", f"{A['times']['B_and_C_edit_rule_text_s']} s to edit, then {A['compile_trials']['2025-26'][0]['latency_s']:.0f} s for a failed attempt and {A['compile_trials']['2025-26'][1]['latency_s']:.0f} s for the one we ship"],
['What broke', 'nothing', f"{A['query']['2025-26']['silent']} of {A['query']['2025-26']['checked']} totals wrong, but it was already this unreliable", 'the first attempt crashed (a visible error); the second passed unedited'],
['Silent failures', A['engine']['2025-26']['silent'], A['query']['2025-26']['silent'], A['compiled']['2025-26']['silent']]])}}

Times are for a coding agent making the edits, after the law had been read; they leave out research and a person's review. Compare the steps, not the seconds. Official answers for the new year also had to be collected from the calculator before any of the three could be trusted. B never gave the other year's answer ({{A['query']['2025-26'].get('other_years_answer', 0)}} cases), so its errors are arithmetic and rule-application slips rather than old law.

**How each design fails silently.** Using last year's rules this year gives {{A['stale']['silently_wrong']}} wrong totals and {{A['stale']['loud']}} errors. The engine therefore refuses a year that has no rules file. We also simulated updating only some of the three numbers:

{{partial_table(A)}}

Loading checks alone caught {{sum(x['refused_at_load'] for x in A['partial'])}} of {{len(A['partial'])}}. The official suite caught all {{len(A['partial'])}}. That is why no rules ship without it.

## Final design for 100,000 users

```
message -> LLM extracts facts with quotes -> code checks quotes, asks questions -> user confirms the figures
        -> hand-coded engine + yearly rules file -> answer with clause for every line
release: rules file -> official suite -> cross-check against LLM-compiled rules -> human approval
```

{{table(['Component', 'Type', 'Why, from the measurements'], [
['Read the message', 'LLM', f"{A['parser']['right']}/50 right against {A['regex_parser']['right']}/50 for regex, which guessed silently {A['regex_parser']['silent']} times"],
['Check quotes, convert amounts, choose questions', 'Rule', f"{A['parser']['silent']} silent guesses in 50; the same input always gets the same question"],
['Compute tax and pick the regime', 'Rule', f"{ratio(A['engine']['2025-26'])} right in {A['engine']['2025-26']['latency_us']:.0f} µs; the LLM managed {ratio(A['query']['2025-26'])}"],
['Explain the answer', 'Rule', 'every line carries its clause and adds up; B did this for ' + ratio(A['query']['2024-25'], 'traced')],
['Second implementation before release', 'LLM writes, then rule', f"{A['cross_check']['2025-26']} disagreements in 20,000 random people, for {usd(A['compile_trials']['2025-26'][1]['usd'])} a year"],
['Approve a rules file', 'Rule plus a person', f"the suite caught {len(A['partial'])}/{len(A['partial'])} half-finished updates; loading checks caught {sum(x['refused_at_load'] for x in A['partial'])}"]])}}

**Why not ship C?** It is as accurate and as fast as A. A yearly change in A is a few numbers in a file a tax expert can read; in C it is a new program to review. C is worth more as an independent check on A.

**Cost and load.** At one message each, 100,000 users cost about {{usd(A['parser']['usd_per_1000']*100)}} in LLM calls; B would cost {{usd(A['query']['2025-26']['usd_per_1000']*100)}} and be wrong about half the time. One CPU core computes about {{n(1e6/A['engine']['2025-26']['latency_us'])}} taxes a second, so the engine needs no scaling work. The LLM is the bottleneck: it needs a paid quota for the July filing peak, and a plain form as the fallback when it is slow or down. The form skips the LLM entirely. The service keeps no state; log the rules version, inputs and quotes for audit, with personal data removed.

**Staying correct through the next Budget**
1. A new year needs a new rules file. Until it is approved, the engine refuses that year.
2. A person turns the Finance Act into the rule text and the rules file. The LLM compiles its own version from the rule text.
3. Compare the two on 20,000 random people. This works before the Department updates its calculator. It cannot catch a mistake in the rule text, which both versions share, so a second person checks that text against the Act.
4. When the official calculator is updated, collect new expected answers and require a 100% match.
5. A structural change, such as a new kind of relief, needs new engine code. The rules file only covers numbers.

**Out of scope:** other income, non-residents, deductions beyond the brief's list, TDS and interest.
