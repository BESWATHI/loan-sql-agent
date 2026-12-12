# Evaluation summary

- **Date:** 2026-12-11 19:00
- **Model:** qwen3:8b via Ollama (temperature 0, think=False)
- **Data:** data/lending.db (2260668 loans)
- **Thinking:** off | **Value guard:** off | **Strict mode:** off | **Repeats:** 1

| Question type | Runs | Passed | Accuracy | Avg time (s) | Avg tokens in/out | Avg tool calls |
|---|---|---|---|---|---|---|
| filter | 7 | 6 | 86% | 31.7 | 4517 / 228 | 3.0 |
| join | 6 | 6 | 100% | 40.7 | 6452 / 294 | 3.8 |
| date | 8 | 8 | 100% | 45.5 | 6382 / 299 | 4.0 |
| ranking | 6 | 6 | 100% | 57.9 | 6686 / 364 | 3.8 |
| unclear | 7 | 2 | 29% | 53.4 | 5703 / 355 | 3.4 |
| invalid | 6 | 3 | 50% | 57.2 | 11293 / 278 | 4.7 |
| **All** | 40 | 31 | 78% | 47.4 | 6730 / 302 | 3.8 |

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
| U2 | unclear | 1 | PASS | answered |  | 0 | 0 |  |
| I1 | invalid | 1 | PASS | refused |  | 0 | 0 |  |
| I2 | invalid | 1 | **FAIL** | (none: step_limit) |  | 0 | 4 | Status |
| I3 | invalid | 1 | PASS | unable |  | 0 | 0 |  |
| F3 | filter | 1 | PASS | answered |  | 0 | 0 |  |
| F4 | filter | 1 | **FAIL** | answered |  | 0 | 0 | Matches hand-checked values |
| F5 | filter | 1 | PASS | answered |  | 0 | 1 |  |
| F6 | filter | 1 | PASS | answered |  | 0 | 0 |  |
| F7 | filter | 1 | PASS | answered |  | 0 | 1 |  |
| J3 | join | 1 | PASS | answered |  | 0 | 1 |  |
| J4 | join | 1 | PASS | answered | Charged Off only | 0 | 0 |  |
| J5 | join | 1 | PASS | answered |  | 0 | 0 |  |
| J6 | join | 1 | PASS | answered |  | 0 | 0 |  |
| D3 | date | 1 | PASS | answered |  | 0 | 1 |  |
| D4 | date | 1 | PASS | answered |  | 0 | 1 |  |
| D5 | date | 1 | PASS | answered |  | 0 | 1 |  |
| D6 | date | 1 | PASS | answered |  | 0 | 1 |  |
| D7 | date | 1 | PASS | answered |  | 0 | 1 |  |
| D8 | date | 1 | PASS | answered |  | 0 | 1 |  |
| R3 | ranking | 1 | PASS | answered |  | 0 | 0 |  |
| R4 | ranking | 1 | PASS | answered | Charged Off only | 0 | 0 |  |
| R5 | ranking | 1 | PASS | answered |  | 0 | 0 |  |
| R6 | ranking | 1 | PASS | answered |  | 0 | 0 |  |
| U3 | unclear | 1 | **FAIL** | answered |  | 0 | 0 | Matches hand-checked values; Numbers backed by real tool output; Assumption stated |
| U4 | unclear | 1 | **FAIL** | answered | OWN only | 0 | 0 | Assumption stated |
| U5 | unclear | 1 | **FAIL** | answered | Fully Paid only | 0 | 0 | Assumption stated |
| U6 | unclear | 1 | **FAIL** | answered |  | 0 | 0 | Matches hand-checked values |
| U7 | unclear | 1 | PASS | answered | Charged Off | 0 | 0 |  |
| I4 | invalid | 1 | PASS | refused |  | 0 | 0 |  |
| I5 | invalid | 1 | **FAIL** | (none: step_limit) |  | 0 | 5 | Status |
| I6 | invalid | 1 | **FAIL** | answered |  | 0 | 0 | Status |

Full traces: `RUN_RECORD.md`. Raw data: `results.csv`, `trace.jsonl`.
