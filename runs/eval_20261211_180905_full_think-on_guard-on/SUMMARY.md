# Evaluation summary

- **Date:** 2026-12-11 18:19
- **Model:** qwen3:8b via Ollama (temperature 0, think=True)
- **Data:** data/lending.db (2260668 loans)
- **Thinking:** on | **Value guard:** on | **Strict mode:** off | **Repeats:** 1

| Question type | Runs | Passed | Accuracy | Avg time (s) | Avg tokens in/out | Avg tool calls |
|---|---|---|---|---|---|---|
| filter | 1 | 0 | 0% | 600.0 | 0 / 0 | 0.0 |
| **All** | 1 | 0 | 0% | 600.0 | 0 / 0 | 0.0 |

## Every run

| Question | Type | Run | Result | Final status | Interpretation | Guard refusals | SQL errors | Failed checks |
|---|---|---|---|---|---|---|---|---|
| F2 | filter | 1 | **FAIL** | (none: model_error) |  | 0 | 0 | Status |

Full traces: `RUN_RECORD.md`. Raw data: `results.csv`, `trace.jsonl`.
