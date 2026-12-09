# Evaluation summary

- **Date:** 2026-12-08 19:21
- **Model:** qwen3:8b via Ollama (temperature 0, think=False)
- **Data:** data/lending.db (2260668 loans)
- **Thinking:** off | **Value guard:** on | **Repeats:** 1

| Question type | Runs | Passed | Accuracy | Avg time (s) | Avg tokens in/out | Avg tool calls |
|---|---|---|---|---|---|---|
| filter | 2 | 2 | 100% | 25.8 | 4919 / 238 | 3.0 |
| unclear | 1 | 0 | 0% | 9.9 | 2471 / 146 | 2.0 |
| **All** | 3 | 2 | 67% | 20.5 | 4103 / 207 | 2.7 |

## Every run

| Question | Type | Run | Result | Final status | Interpretation | Guard refusals | SQL errors | Failed checks |
|---|---|---|---|---|---|---|---|---|
| F1 | filter | 1 | PASS | answered |  | 0 | 0 |  |
| F2 | filter | 1 | PASS | answered |  | 0 | 0 |  |
| U1 | unclear | 1 | **FAIL** | answered | Default only | 0 | 0 | Assumption stated |

Full traces: `RUN_RECORD.md`. Raw data: `results.csv`, `trace.jsonl`.
