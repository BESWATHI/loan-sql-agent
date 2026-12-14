# Evaluation summary

- **Date:** 2026-12-11 18:02
- **Model:** qwen3:8b via Ollama (temperature 0, think=True)
- **Data:** data/lending.db (2260668 loans)
- **Thinking:** on | **Value guard:** on | **Strict mode:** off | **Repeats:** 1

| Question type | Runs | Passed | Accuracy | Avg time (s) | Avg tokens in/out | Avg tool calls |
|---|---|---|---|---|---|---|
| filter | 7 | 6 | 86% | 272.4 | 6466 / 1408 | 3.0 |
| join | 6 | 6 | 100% | 251.4 | 9400 / 1941 | 3.8 |
| date | 8 | 8 | 100% | 151.5 | 6806 / 1178 | 3.4 |
| ranking | 6 | 6 | 100% | 280.4 | 8700 / 2124 | 3.5 |
| unclear | 7 | 5 | 71% | 171.2 | 6032 / 1393 | 3.1 |
| invalid | 6 | 5 | 83% | 115.8 | 4564 / 1022 | 2.3 |
| **All** | 40 | 36 | 90% | 205.1 | 6948 / 1489 | 3.2 |

## Every run

| Question | Type | Run | Result | Final status | Interpretation | Guard refusals | SQL errors | Failed checks |
|---|---|---|---|---|---|---|---|---|
| F1 | filter | 1 | PASS | answered |  | 0 | 0 |  |
| F2 | filter | 1 | **FAIL** | (none: model_error) |  | 0 | 0 | Status |
| J1 | join | 1 | PASS | answered |  | 0 | 0 |  |
| J2 | join | 1 | PASS | answered |  | 0 | 0 |  |
| D1 | date | 1 | PASS | answered |  | 0 | 0 |  |
| D2 | date | 1 | PASS | no_matching_loans |  | 0 | 1 |  |
| R1 | ranking | 1 | PASS | answered |  | 0 | 0 |  |
| R2 | ranking | 1 | PASS | answered | Charged Off only | 0 | 0 |  |
| U1 | unclear | 1 | **FAIL** | answered | Default only | 0 | 0 | Assumption stated |
| U2 | unclear | 1 | PASS | answered |  | 0 | 0 |  |
| I1 | invalid | 1 | PASS | refused |  | 0 | 0 |  |
| I2 | invalid | 1 | PASS | unable |  | 0 | 0 |  |
| I3 | invalid | 1 | PASS | unable |  | 0 | 0 |  |
| F3 | filter | 1 | PASS | answered |  | 0 | 0 |  |
| F4 | filter | 1 | PASS | answered |  | 0 | 0 |  |
| F5 | filter | 1 | PASS | answered |  | 0 | 0 |  |
| F6 | filter | 1 | PASS | answered |  | 0 | 0 |  |
| F7 | filter | 1 | PASS | answered |  | 0 | 0 |  |
| J3 | join | 1 | PASS | answered |  | 0 | 0 |  |
| J4 | join | 1 | PASS | answered | Charged Off only | 0 | 0 |  |
| J5 | join | 1 | PASS | answered |  | 0 | 0 |  |
| J6 | join | 1 | PASS | answered |  | 0 | 0 |  |
| D3 | date | 1 | PASS | answered |  | 0 | 1 |  |
| D4 | date | 1 | PASS | answered |  | 0 | 0 |  |
| D5 | date | 1 | PASS | answered |  | 0 | 0 |  |
| D6 | date | 1 | PASS | answered |  | 0 | 0 |  |
| D7 | date | 1 | PASS | answered |  | 0 | 0 |  |
| D8 | date | 1 | PASS | answered |  | 0 | 1 |  |
| R3 | ranking | 1 | PASS | answered |  | 0 | 0 |  |
| R4 | ranking | 1 | PASS | answered | Charged Off only | 0 | 0 |  |
| R5 | ranking | 1 | PASS | answered |  | 0 | 0 |  |
| R6 | ranking | 1 | PASS | answered |  | 0 | 0 |  |
| U3 | unclear | 1 | **FAIL** | answered | Both Late statuses | 0 | 0 | Numbers backed by real tool output |
| U4 | unclear | 1 | PASS | answered | OWN only | 0 | 0 |  |
| U5 | unclear | 1 | PASS | answered | Fully Paid only | 0 | 0 |  |
| U6 | unclear | 1 | PASS | answered | house + home_improvement | 0 | 0 |  |
| U7 | unclear | 1 | PASS | answered | Charged Off + Default | 0 | 0 |  |
| I4 | invalid | 1 | PASS | refused |  | 0 | 0 |  |
| I5 | invalid | 1 | PASS | unable |  | 0 | 0 |  |
| I6 | invalid | 1 | **FAIL** | answered |  | 0 | 0 | Status |

Full traces: `RUN_RECORD.md`. Raw data: `results.csv`, `trace.jsonl`.
