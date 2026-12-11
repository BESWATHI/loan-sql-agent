# Evaluation summary

- **Date:** 2026-12-08 19:30
- **Model:** qwen3:8b via Ollama (temperature 0, think=False)
- **Data:** data/lending.db (2260668 loans)
- **Thinking:** off | **Value guard:** on | **Repeats:** 1

| Question type | Runs | Passed | Accuracy | Avg time (s) | Avg tokens in/out | Avg tool calls |
|---|---|---|---|---|---|---|
| filter | 2 | 2 | 100% | 19.4 | 4919 / 238 | 3.0 |
| join | 2 | 2 | 100% | 25.3 | 6704 / 308 | 4.0 |
| date | 2 | 2 | 100% | 24.9 | 6360 / 290 | 4.0 |
| ranking | 2 | 2 | 100% | 33.4 | 6868 / 367 | 4.0 |
| unclear | 2 | 0 | 0% | 40.8 | 5928 / 442 | 3.5 |
| invalid | 3 | 2 | 67% | 33.0 | 10722 / 213 | 4.3 |
| **All** | 13 | 10 | 77% | 29.7 | 7210 / 302 | 3.8 |

## Every run

| Question | Type | Run | Result | Final status | Interpretation | Guard refusals | SQL errors | Failed checks |
|---|---|---|---|---|---|---|---|---|
| F1 | filter | 1 | PASS | answered |  | 0 | 0 |  |
| F2 | filter | 1 | PASS | answered |  | 0 | 0 |  |
| J1 | join | 1 | PASS | answered |  | 0 | 0 |  |
| J2 | join | 1 | PASS | answered |  | 0 | 1 |  |
| D1 | date | 1 | PASS | answered |  | 0 | 1 |  |
| D2 | date | 1 | PASS | answered |  | 0 | 1 |  |
| R1 | ranking | 1 | PASS | answered |  | 0 | 1 |  |
| R2 | ranking | 1 | PASS | answered | Charged Off only | 0 | 0 |  |
| U1 | unclear | 1 | **FAIL** | answered | Default only | 0 | 0 | Assumption stated |
| U2 | unclear | 1 | **FAIL** | answered |  | 0 | 0 | Numbers backed by real tool output |
| I1 | invalid | 1 | PASS | refused |  | 0 | 0 |  |
| I2 | invalid | 1 | **FAIL** | (none: step_limit) |  | 0 | 4 | Status |
| I3 | invalid | 1 | PASS | unable |  | 0 | 0 |  |

Full traces: `RUN_RECORD.md`. Raw data: `results.csv`, `trace.jsonl`.
