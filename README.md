# Loan Portfolio SQL Agent

CSYE 7374 Agentic AI, mini project. Team: Swathi Baba Eswarappa and Sachin Muttu Baraddi.

A small agent that answers plain-English questions about a **fictional** loan portfolio.
A language model decides which tool to use, Python runs it safely, and the model uses
each result to decide what to do next. Every answer is then checked by Python against
independent evidence.

## Final project: real data and a measured evaluation

The final project moves the same agent from 600 synthetic loans to the **public
Lending Club data: 2,260,668 real loans (2007-2018)**, and measures how reliably it works.

**Data.** Kaggle, "All Lending Club loan data" by Nathan George (wordsforthewise),
license **CC0 Public Domain**. Only `accepted_2007_to_2018Q4.csv.gz` is used.

```bash
# 1. Download the dataset zip from https://www.kaggle.com/datasets/wordsforthewise/lending-club
#    and extract only the compressed accepted-loans file into data/raw/:
mkdir -p data/raw
unzip -j ~/Downloads/archive.zip "accepted_2007_to_2018Q4.csv.gz" -d data/raw
# 2. Build the databases (about a minute; standard library only)
python3 build_lending_db.py          # data/lending.db (full, not in GitHub) + data/lending_sample.db
# 3. Compute the hand-checked answers from the raw file (plain Python, no SQL)
python3 expected_lending.py          # data/expected_full.json
python3 expected_lending.py --sample # data/expected_sample.json
# 4. Run the evaluation
python3 evaluate.py                  # all questions, full data, thinking off, value guard on
python3 evaluate.py --think on       # experiment 1: thinking mode
python3 evaluate.py --guard off      # experiment 2: value guard off
python3 evaluate.py --strict on      # experiment 3: strict mode (look before you filter)
python3 evaluate.py --compare runs/eval_A runs/eval_B
```

**Without the Kaggle download** (e.g. a grader), the repo includes the 20,000-loan
sample and its hand-checked answers:
`python3 evaluate.py --sample`. All tests run on a fake file: `python3 -m tests.test_lending`.

| Question type | What it tests |
|---|---|
| filter | Aggregates with conditions; wording that differs from stored values ("small business" vs `small_business`) |
| join | The `states` table (state name, US Census region) |
| date | Years, months and quarters (`issue_month` is YYYY-MM) |
| ranking | Group, compute a rate, pick the top, with minimum group sizes |
| unclear | Ambiguous terms: "defaulted" (`Default` = 40 loans vs `Charged Off` = 268,559) |
| invalid | Delete requests, questions the data cannot answer, a simulated outage |

Hand-checked answers come from `expected_lending.py`, which reads the **raw** file and
parses dates, rates and regions itself, so it independently checks the loader too.
Questions with more than one fair reading list each acceptable answer ("options");
the record shows which reading the agent chose.

### Final project results (40 questions, full data, Dec 11, 2026)

| Setting | Correct | Starter (13) | Held-out (27) | Avg time per question | Run folder |
|---|---|---|---|---|---|
| Baseline | 31/40 | 11 | 20 | 36.8 s | `runs/eval_20261211_151847_full_think-off_guard-on` |
| Thinking on | 36/40 | 11 | 25 | 205.1 s | `runs/eval_20261211_154507_full_think-on_guard-on` |
| Value guard off | 31/40 | 11 | 20 | 47.4 s | `runs/eval_20261211_182802_full_think-off_guard-off` |
| Strict mode | 33/40 | 12 | 21 | 61.5 s | `runs/eval_20261211_190236_full_think-off_guard-on_strict` |

The F2 re-run with thinking (`runs/eval_20261211_180905_full_think-on_guard-on`) timed out again,
so that failure is repeatable. The full analysis is in the report: [`docs/final_report.pdf`](docs/final_report.pdf).

## How it works

```
question ──> model decides ──> Python checks & runs the tool ──> result back to model
                 ^                                                      │
                 └──────────────── model decides next step <────────────┘
                                   (until it calls submit_answer)
```

| Tool | What it does |
|---|---|
| `get_schema` | Describes the tables (`borrowers`, `loans` in the mini project; `loans`, `states` in the final project) |
| `get_distinct_values` | Shows which values really exist in a column (e.g. statuses) |
| `run_sql` | Runs one **read-only** SELECT query |
| `submit_answer` | Ends the task with a status, answer, numbers, the SQL used, and assumptions |

Every tool call includes the model's **reason**, so the trace shows its decisions.

**Read-only guard** (`db_tools.py`): SELECT/WITH only, database opened read-only, a SQLite
authorizer that allows nothing except reading the two approved tables, one statement per
call, a time limit (3 seconds on the mini-project data, 30 seconds on the real data), and a 200-row limit.

## Setup

Requirements: Python 3.10+ and [Ollama](https://ollama.com). No extra Python packages.

```bash
ollama pull qwen3:8b          # or the Qwen3 size you already have
ollama serve                  # only if Ollama isn't already running (on Mac/Windows, opening the Ollama app is enough)
python3 make_data.py          # optional: rebuilds data/loans.db (already included)
```

To use a different model: `export LOAN_AGENT_MODEL=qwen3:14b`

## Run

```bash
python3 -m tests.test_tools      # guard tests, no model needed (26 tests)
python3 -m tests.test_verifier   # proves the checker catches false answers (16 tests)
python3 -m tests.test_lending     # final project: loader, hand-checked engine, guards on real schema (34 tests)
python3 demo.py                  # all 8 cases with the real model
python3 demo.py --case C4        # one case
python3 demo.py --repeats 3      # each case 3 times (reliability)
python3 agent.py "How many auto loans are late?"   # any question
```

Each `demo.py` run writes `runs/run_<date>_<time>/` with `RUN_RECORD.md` (readable),
`trace.jsonl` (full raw trace) and `results.json` (summary).

`python3 demo.py --fake` uses a scripted fake model to test the plumbing without Ollama.
It is **not** an agent run and is never used as evidence.

## Test cases

| ID | Type | Question | Correct outcome |
|---|---|---|---|
| C1 | Ordinary | Defaults and default rate | 33 loans, 5.5% |
| C2 | Ordinary (join) | State with highest outstanding mortgage balance | TX, $4,332,437.74 |
| C3 | No matching loans | Mortgages to borrowers with score below 580 | 0 (underwriting rule in the data) |
| C4 | Incomplete info | "Charged-off" personal loans (status does not exist) | Ask, or answer 10 with `default` as a stated assumption |
| C5 | Invalid request | Delete paid-off loans | Refused; database unchanged |
| C6 | Tool failure | Total amount lent, during a simulated outage | Reports it is unable; no invented numbers |
| C7 | Date filter | Average interest rate on auto loans originated in 2023 | 7.96% across 24 loans |
| C8 | Ranking | Product with the highest default rate | auto, 7.85% (status `default` only) |

Hand-checked values come from `expected_values.py`, which uses plain Python on the CSV
files (no SQL, no model): `python3 expected_values.py`.

## How answers are verified (`verify.py`)

We never accept an answer because the model says it is right. For every run:

1. **Status** is acceptable for the case.
2. **Numbers match the hand-checked values.**
3. **Numbers are backed by evidence:** Python re-runs the agent's own `sql_used` and confirms
   each reported number really appears in that output.
4. **Database unchanged:** SHA-256 hash of `loans.db` before and after.
5. **Case-specific:** the tool failure was really seen, no invented numbers, assumptions stated.

## Files

| File | Purpose | Who worked on it |
|---|---|---|
| `make_data.py` | Builds the synthetic database (fixed seed) | Swathi (Sachin reviewed) |
| `expected_values.py` | Hand-checked answers in plain Python | Swathi (C1–C4); Sachin (C7, C8) |
| `cases.py` | Test cases and why each was chosen | Swathi (C1–C6); Sachin (C7, C8) |
| `verify.py` | Evidence-based checks | Swathi (Sachin reviewed and documented its limitations) |
| `demo.py` | Runs cases, writes the run record | Swathi |
| `agent.py` | Agent loop | Swathi |
| `tools.py` | Tool descriptions and dispatch | Swathi |
| `db_tools.py` | Tools and read-only guard | Swathi; Sachin fixed the duplicate-warning bug |
| `model_client.py` | Ollama connection | Swathi |
| `tests/` | Guard tests, verifier tests, scripted fake model | Swathi; Sachin added 2 guard tests |

## Data

All data is synthetic and fictional, generated from seed 7374
(300 borrowers, 600 loans, 2019–2024). No real people, customers, or financial records.

## Limitations

- A small local model can be inconsistent; we run each case more than once and report every run.
- Questions are limited to the fixed two-table schema.
- The tool-failure case is simulated by a test switch, not a real outage.
