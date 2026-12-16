# AI usage

**Claude Code (Claude Opus 5.5) wrote nearly all of this repository**: code, tests, the plain-language descriptions, the rule text summaries and these reports. It worked from the assignment PDF and ran the measurements itself. Expected tax values did not come from it; they came from the Income Tax Department's calculators, driven through a browser.

| Tool | Used for |
|---|---|
| Claude Code | Design, code, tests, collecting official calculator results, drafting documents, reviewing the LLM-compiled rules |
| Gemini 3.5 Flash-Lite | Part of the product: reading messages. Also measured: computing tax directly, general data review |
| Gemini 4 Hydrogen, Gemini 3.6 Flash | Compiling rule text into Python (FY 2024-25 and FY 2025-26) |
| Gemini Decision 2 | Part of the product: yes/no questions about new text values |

Every Gemini answer behind a reported number is in `llm_cache/` with its measured time and token count.

## Where the AI was wrong, and how it was caught

Claude wrote in the rule text that tax is rounded to the nearest rupee, and coded the engine the same way. Its own tests would have agreed, because they came from the same assumption. The first comparison with the Department's calculator failed on 131 of 494 totals, nearly all by ₹1. The calculator drops paise instead of rounding. The engine and rule text were corrected, and all 494 then matched.

The lesson shaped the design: expected values must come from outside the code being tested.

Smaller mistakes, also caught by measuring:
- The first near-duplicate model found 47% of cases, because real duplicates in the training data were labelled "not duplicate". Removing them and changing the model raised it to 91%.
- The duplicate score for LLM review was too harsh: in a shuffled sample either row of a pair is a right answer, and only one was accepted. It was noticed by reading the raw answers, and fixed.

- The first pipeline sent unseen complaint and descriptor pairs to the LLM, and the draft report said this raised detection from 0% to 90%. That compared it with no check at all. The statistical check already caught 87% with no false alarms, so the LLM was removed from that check.

The earlier figures in this section describe earlier versions, so `run_all.py` does not reproduce them.
