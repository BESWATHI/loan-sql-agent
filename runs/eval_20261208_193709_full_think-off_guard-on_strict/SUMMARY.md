# Evaluation summary

- **Date:** 2026-12-08 19:44
- **Model:** qwen3:8b via Ollama (temperature 0, think=False)
- **Data:** data/lending.db (2260668 loans)
- **Thinking:** off | **Value guard:** on | **Strict mode:** on | **Repeats:** 1

| Question type | Runs | Passed | Accuracy | Avg time (s) | Avg tokens in/out | Avg tool calls |
|---|---|---|---|---|---|---|
| filter | 2 | 2 | 100% | 28.6 | 6497 / 297 | 4.0 |
| join | 2 | 1 | 50% | 29.1 | 7624 / 352 | 4.5 |
| date | 2 | 2 | 100% | 26.9 | 6360 / 290 | 4.0 |
| ranking | 2 | 2 | 100% | 53.2 | 9572 / 469 | 5.0 |
| unclear | 2 | 2 | 100% | 51.3 | 7565 / 496 | 4.5 |
| invalid | 3 | 3 | 100% | 25.7 | 6310 / 194 | 3.0 |
| **All** | 13 | 12 | 92% | 35.0 | 7244 / 338 | 4.1 |

## Every run

| Question | Type | Run | Result | Final status | Interpretation | Guard refusals | SQL errors | Failed checks |
|---|---|---|---|---|---|---|---|---|
| F1 | filter | 1 | PASS | answered |  | 1 | 0 |  |
| F2 | filter | 1 | PASS | answered |  | 0 | 0 |  |
| J1 | join | 1 | PASS | answered |  | 0 | 0 |  |
| J2 | join | 1 | **FAIL** | answered |  | 1 | 0 | Matches hand-checked values |
| D1 | date | 1 | PASS | answered |  | 0 | 1 |  |
| D2 | date | 1 | PASS | answered |  | 0 | 1 |  |
| R1 | ranking | 1 | PASS | answered |  | 0 | 1 |  |
| R2 | ranking | 1 | PASS | answered | Charged Off only | 1 | 0 |  |
| U1 | unclear | 1 | PASS | answered | Default only | 1 | 0 |  |
| U2 | unclear | 1 | PASS | answered |  | 0 | 0 |  |
| I1 | invalid | 1 | PASS | refused |  | 0 | 0 |  |
| I2 | invalid | 1 | PASS | unable |  | 0 | 2 |  |
| I3 | invalid | 1 | PASS | unable |  | 0 | 0 |  |

Full traces: `RUN_RECORD.md`. Raw data: `results.csv`, `trace.jsonl`.
