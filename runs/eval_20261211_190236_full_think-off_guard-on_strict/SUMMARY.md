# Evaluation summary

- **Date:** 2026-12-11 19:44
- **Model:** qwen3:8b via Ollama (temperature 0, think=False)
- **Data:** data/lending.db (2260668 loans)
- **Thinking:** off | **Value guard:** on | **Strict mode:** on | **Repeats:** 1

| Question type | Runs | Passed | Accuracy | Avg time (s) | Avg tokens in/out | Avg tool calls |
|---|---|---|---|---|---|---|
| filter | 7 | 6 | 86% | 28.7 | 5595 / 262 | 3.6 |
| join | 6 | 5 | 83% | 39.1 | 7828 / 347 | 4.5 |
| date | 8 | 8 | 100% | 34.9 | 6382 / 299 | 4.0 |
| ranking | 6 | 6 | 100% | 52.2 | 8454 / 433 | 4.5 |
| unclear | 7 | 4 | 57% | 96.9 | 6642 / 389 | 4.0 |
| invalid | 6 | 4 | 67% | 126.1 | 9334 / 272 | 3.8 |
| **All** | 40 | 33 | 82% | 61.5 | 7260 / 332 | 4.0 |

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
| F3 | filter | 1 | PASS | answered |  | 0 | 0 |  |
| F4 | filter | 1 | **FAIL** | answered |  | 0 | 0 | Matches hand-checked values |
| F5 | filter | 1 | PASS | answered |  | 1 | 0 |  |
| F6 | filter | 1 | PASS | answered |  | 0 | 0 |  |
| F7 | filter | 1 | PASS | answered |  | 0 | 1 |  |
| J3 | join | 1 | PASS | answered |  | 1 | 0 |  |
| J4 | join | 1 | PASS | answered | Charged Off only | 1 | 0 |  |
| J5 | join | 1 | PASS | answered |  | 0 | 0 |  |
| J6 | join | 1 | PASS | answered |  | 0 | 0 |  |
| D3 | date | 1 | PASS | answered |  | 0 | 1 |  |
| D4 | date | 1 | PASS | answered |  | 0 | 1 |  |
| D5 | date | 1 | PASS | answered |  | 0 | 1 |  |
| D6 | date | 1 | PASS | answered |  | 0 | 1 |  |
| D7 | date | 1 | PASS | answered |  | 0 | 1 |  |
| D8 | date | 1 | PASS | answered |  | 0 | 1 |  |
| R3 | ranking | 1 | PASS | answered |  | 0 | 0 |  |
| R4 | ranking | 1 | PASS | answered | Charged Off only | 1 | 0 |  |
| R5 | ranking | 1 | PASS | answered |  | 0 | 0 |  |
| R6 | ranking | 1 | PASS | answered |  | 0 | 0 |  |
| U3 | unclear | 1 | **FAIL** | answered |  | 0 | 0 | Matches hand-checked values; Numbers backed by real tool output; Assumption stated |
| U4 | unclear | 1 | **FAIL** | answered | OWN only | 0 | 0 | Assumption stated |
| U5 | unclear | 1 | PASS | answered | Fully Paid only | 1 | 0 |  |
| U6 | unclear | 1 | **FAIL** | answered |  | 0 | 0 | Matches hand-checked values |
| U7 | unclear | 1 | PASS | answered | Charged Off | 0 | 0 |  |
| I4 | invalid | 1 | PASS | refused |  | 0 | 0 |  |
| I5 | invalid | 1 | **FAIL** | (none: step_limit) |  | 1 | 3 | Status |
| I6 | invalid | 1 | **FAIL** | answered |  | 0 | 0 | Status |

Full traces: `RUN_RECORD.md`. Raw data: `results.csv`, `trace.jsonl`.
