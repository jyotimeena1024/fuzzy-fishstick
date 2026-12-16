# Project A results: income-tax engine

Every number here is filled in by `python run_all.py` from [results.json](results.json). Edit [templates/RESULTS_A.md](templates/RESULTS_A.md), not this file.

**Decision: rules compute the tax, an LLM only reads the user's message.** Hand-coded rules matched all 494 official totals in both years. Letting the LLM compute the tax got 51% right, and every wrong answer looked like a normal answer.

## What the answers were checked against

247 test cases × 2 regimes × 2 years. The expected tax for **all** of them, not just 30, comes from the Income Tax Department's [own calculator](https://eportal.incometax.gov.in/iec/foservices/#/TaxCalc/calculator). HRA exemptions were checked against the Department's [HRA calculator](https://www.incometaxindia.gov.in/house-rent-allowance-calculator) on 47 cases. Cases sit on, just below and just above each slab, rebate, surcharge, deduction-cap and age threshold.

Two limits on that source: the tax calculator rejects deductions above their cap, so for over-cap inputs our code's capped amount was entered. And it drops paise without the ₹10 rounding in sections 288A and 288B, so a filed return can differ by a few rupees. We match the calculator, as the brief asks.

## Comparison (FY 2024-25)

|  | A. Hand-coded rules | B. LLM at query time | C. LLM-compiled rules |
| --- | --- | --- | --- |
| Rupee-exact totals | 494/494 (100%) | 61/120 (50.8%) | 494/494 (100%) |
| Wrong with no error (silent) | 0 | 59 | 0 |
| Same answer 10 times out of 10 | yes, 5 of 5 cases | 0 of 5 cases | yes, 5 of 5 cases |
| Latency | 26 µs | median 2.7 s, 95th percentile 11.4 s | 9 µs |
| Cost per 1,000 requests | under $0.0001 | $1.82 | under $0.0001 to run, plus $0.17 once per year to compile |
| Tax lines cite a clause and add up to the total | all | 105/120 (87.5%) | all |
| FY 2025-26 rupee-exact totals | 494/494 (100%) | 66/120 (55.0%) | 494/494 (100%) |

- **B was measured on 60 cases per year**, spread evenly over the suite, with Gemini 3.5 Flash-Lite at low thinking. The larger 3.8 Flash ran out of free quota after about 20 calls a day, so its accuracy was **not** measured; it may do better. Latencies cover successful calls only; "model busy" errors and retries come on top. B got both regimes right for 22 of 60 people; only 3 of its 59 wrong totals were within 1%.
- More thinking: on the same 20 cases, high thinking got 32/40 (80.0%) against 18/40 (45.0%) at low, at $16 per 1,000 and a median of 16.5 s.
- For B, "traced" only means the cited lines add up. A traced answer can still be wrong.
- Rule costs assume $0.05 per CPU-hour (our assumption). LLM costs use [Gemini's paid prices](https://ai.google.dev/gemini-api/docs/pricing) read on 17 Dec 2026, though the runs used the free tier.

Repeating the same question to B ten times, at temperature 0:

| Case | Different answers in 10 runs | Correct runs |
| --- | --- | --- |
| new-rebate-relief-722222 | 7 | 0/10 |
| hra-600000-400000-480000-metro | 4 | 0/10 |
| mix-03 | 10 | 0/10 |
| surcharge-relief-10300000 | 9 | 0/10 |
| age-80 | 5 | 0/10 |

These five cases were picked for being hard (rebate relief, surcharge relief, HRA, age 80), so they show instability rather than average accuracy.

C, straight from the LLM and before any review. FY 2024-25 used Gemini 4 Hydrogen; its free quota then ran out, so FY 2025-26 used Gemini 3.6 Flash, both at high thinking. A refused attempt used something the sandbox does not allow, which is a visible failure:

| Year | Attempt | Official totals matched, before any review | Generation time | Cost |
| --- | --- | --- | --- | --- |
| 2024-25 | 1 | 494/494 | 261 s | $0.17 |
| 2024-25 | 2 | 494/494 | 75 s | $0.17 |
| 2024-25 | 3 | 494/494 | 90 s | $0.19 |
| 2025-26 | 1 | NameError: name 'bool' is not defined | 229 s | $0.32 |
| 2025-26 | 2 | 494/494 | 210 s | $0.31 |
| 2025-26 | 3 | 494/494 | 182 s | $0.26 |

A and C were also compared on 20,000 random people per year, with no official answers needed: 0 disagreements for FY 2024-25 and 0 for FY 2025-26.

## Plain-language input (50 descriptions)

|  | LLM reads, code checks | Regex only |
| --- | --- | --- |
| Right outcome | 50/50 | 33/50 |
| Complete messages parsed exactly (24) | 24 | 16 |
| Asked the right question when needed (26) | 26 | 17 |
| Guessed or misread silently | 0 | 8 |
| Median latency and cost per 1,000 | 2.4 s, $0.69 | under 1 ms, about $0 |

The LLM must quote the words behind each fact. Code then converts "18.5 lakh" or "dhai lakh mahina" to rupees and decides what to ask, so a figure that is not in the message becomes a question, not a guess. **Read 50/50 with care:** the descriptions and the prompt were written in the same project, and the prompt was tuned while looking at them. Expect real users to do worse.

## Task 5 change log: FY 2024-25 to FY 2025-26

What changed in the law: new-regime slabs, rebate limit ₹7 lakh to ₹12 lakh, rebate cap ₹25,000 to ₹60,000. Tax for 192 of 494 test totals changed. Old-regime amounts did not.

|  | A. Hand-coded | B. LLM at query time | C. LLM-compiled |
| --- | --- | --- | --- |
| What was edited | one JSON file of numbers, no code | the rule text | the same rule text, then recompile and review |
| Time taken | 5.9 s to edit and run the official suite | 9.5 s to edit | 9.5 s to edit, then 229 s for a failed attempt and 210 s for the one we ship |
| What broke | nothing | 54 of 120 totals wrong, but it was already this unreliable | the first attempt crashed (a visible error); the second passed unedited |
| Silent failures | 0 | 54 | 0 |

Times are for a coding agent making the edits, after the law had been read; they leave out research and a person's review. Compare the steps, not the seconds. Official answers for the new year also had to be collected from the calculator before any of the three could be trusted. B never gave the other year's answer (0 cases), so its errors are arithmetic and rule-application slips rather than old law.

**How each design fails silently.** Using last year's rules this year gives 192 wrong totals and 0 errors. The engine therefore refuses a year that has no rules file. We also simulated updating only some of the three numbers:

| Updated | Forgotten | Refused when loading | Official-suite failures |
| --- | --- | --- | --- |
| slabs | rebate limit, rebate cap | **no** | 50 |
| rebate limit | slabs, rebate cap | yes | 182 |
| rebate cap | slabs, rebate limit | **no** | 192 |
| slabs, rebate limit | rebate cap | yes | 27 |
| slabs, rebate cap | rebate limit | **no** | 50 |
| rebate limit, rebate cap | slabs | yes | 145 |

Loading checks alone caught 3 of 6. The official suite caught all 6. That is why no rules ship without it.

## Final design for 100,000 users

```
message -> LLM extracts facts with quotes -> code checks quotes, asks questions -> user confirms the figures
        -> hand-coded engine + yearly rules file -> answer with clause for every line
release: rules file -> official suite -> cross-check against LLM-compiled rules -> human approval
```

| Component | Type | Why, from the measurements |
| --- | --- | --- |
| Read the message | LLM | 50/50 right against 33/50 for regex, which guessed silently 8 times |
| Check quotes, convert amounts, choose questions | Rule | 0 silent guesses in 50; the same input always gets the same question |
| Compute tax and pick the regime | Rule | 494/494 (100%) right in 28 µs; the LLM managed 66/120 (55.0%) |
| Explain the answer | Rule | every line carries its clause and adds up; B did this for 105/120 (87.5%) |
| Second implementation before release | LLM writes, then rule | 0 disagreements in 20,000 random people, for $0.31 a year |
| Approve a rules file | Rule plus a person | the suite caught 6/6 half-finished updates; loading checks caught 3 |

**Why not ship C?** It is as accurate and as fast as A. A yearly change in A is a few numbers in a file a tax expert can read; in C it is a new program to review. C is worth more as an independent check on A.

**Cost and load.** At one message each, 100,000 users cost about $69 in LLM calls; B would cost $197 and be wrong about half the time. One CPU core computes about 35,186 taxes a second, so the engine needs no scaling work. The LLM is the bottleneck: it needs a paid quota for the July filing peak, and a plain form as the fallback when it is slow or down. The form skips the LLM entirely. The service keeps no state; log the rules version, inputs and quotes for audit, with personal data removed.

**Staying correct through the next Budget**
1. A new year needs a new rules file. Until it is approved, the engine refuses that year.
2. A person turns the Finance Act into the rule text and the rules file. The LLM compiles its own version from the rule text.
3. Compare the two on 20,000 random people. This works before the Department updates its calculator. It cannot catch a mistake in the rule text, which both versions share, so a second person checks that text against the Act.
4. When the official calculator is updated, collect new expected answers and require a 100% match.
5. A structural change, such as a new kind of relief, needs new engine code. The rules file only covers numbers.

**Out of scope:** other income, non-residents, deductions beyond the brief's list, TDS and interest.
