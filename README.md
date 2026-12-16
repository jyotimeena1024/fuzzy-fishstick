# Rules vs LLMs: income tax and data quality

Two systems, each built three ways and measured. The short answer: rules do the work, and an LLM reads the text that rules cannot.

| Read | For |
|---|---|
| [RESULTS_A.md](RESULTS_A.md) | Tax engine: comparison, law-change log, final design |
| [RESULTS_B.md](RESULTS_B.md) | Data checks: detection, false alarms, cost, real issues, scale design |
| [DECISION_MATRIX.md](DECISION_MATRIX.md) | Rule, statistics or LLM for each component, with the measurement |
| [AI_USAGE.md](AI_USAGE.md) | What AI did, and where it was wrong |

## Reproduce every number

Python 3.10 or later, about 8 GB of free memory. No API key needed.

```
pip install -r requirements.txt
python run_all.py
```

This runs the tests, measures everything, writes `results.json` and rebuilds the three results files from `templates/`. Gemini answers replay from `llm_cache/`, with their original times and token counts. Speeds are measured live and vary by machine. The seconds in the Task 5 log are recorded, not re-measured.

## Try it

This makes a live Gemini call for a new message, so put `GEMINI_API_KEY=...` in `.env` first (git ignores it).

```
python -m project_a.service "Umar 31, saalana gross salary 15 lakh, 80C mein 1.5 lakh"
python -m project_a.service "I earn 15 lakh, how much tax?"
```

## Where things are

| Path | What |
|---|---|
| `project_a/engine.py`, `rules/` | A: hand-coded engine and one file of numbers per year |
| `project_a/llm_query.py` | B: LLM computes at query time |
| `project_a/compiler.py`, `compiled/` | C: LLM-compiled rules; `compiled/raw/` is the untouched LLM output |
| `project_a/parser.py`, `descriptions.py` | Plain-language input and its 50 test messages |
| `project_a/cases.py`, `data/official.json` | Test cases and the official calculator's answers |
| `project_a/law_change.py` | Task 5 experiments |
| `project_b/profile.py`, `inject.py` | Real issues, and the 12-problem injector |
| `project_b/detect_rules.py`, `detect_stats.py`, `detect_llm.py` | The three detector families |
| `project_b/pipeline.py`, `evaluate.py` | The hybrid pipeline and all measurements |
| `project_b/data/full/` | NYC 311 requests created in 2023, the columns we use; `project_b/download.py` fetched it |
| `common/llm.py` | Gemini client with the replay cache |

The data is committed because New York City keeps editing it: a fresh download gives slightly different counts.
