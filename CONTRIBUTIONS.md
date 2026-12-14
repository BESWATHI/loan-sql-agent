# Individual contributions

> Fill this in together and keep it honest. The rubric grades each person on
> explaining their OWN work. Commit history should match what is written here.

## Swathi Baba Eswarappa (GitHub: BESWATHI)

**Main responsibility:** agent loop and safety; running and debugging the agent

- Set up Ollama with qwen3:8b and ran all the tests and real demo runs on my laptop
- Agent and safety code (`agent.py`, `tools.py`, `db_tools.py`, `model_client.py`, `tests/test_tools.py`): developed with an AI assistant; I tested it, reviewed the results, and decided which changes to make
- Found and analyzed failures in real runs: the C1 evidence problem, C2 passing partly by luck, the C4 failures, and the C1 regression
- Tested the C4 fixes step by step (warning, thinking mode, tool refusal) and re-ran all cases after each change
- Ran the reliability check (18 of 18 passed)
- Reviewed and merged Sachin's pull request (#1), then ran the final 8-case run on the merged code (8 of 8 passed, `run_20261124_104839`)
- Wrote the problem statement; prepared the workflow diagram, slides and project PDF with an AI assistant
- Set up Git and the GitHub repository
- Wrote REPORT.md Sections 1, 2, 5, 7 and Section 4 for C1, C2, and C4

**Final project (real Lending Club data):**
- Chose the public Lending Club dataset (Kaggle, CC0) and wrote `build_lending_db.py`: loads 2,260,668 loans, cleans terms, rates and dates, builds the `states` table and the 20,000-loan sample
- Wrote `expected_lending.py`, which computes the hand-checked answers in plain Python from the raw file, with no SQL, and supports questions with several accepted readings
- Wrote the evaluation runner `evaluate.py` (accuracy, time, tokens, tool calls, `--compare`, `--rescore`) and the 13 starter questions
- Added strict mode to `db_tools.py` (look before you filter, no repeated failing queries, table list in errors), designed on the starter questions before the agent was frozen
- Found and fixed checker and data problems: the U2 false failure (digits inside "Late (31-120 days)"), the D6 crash on a numeric group, and the stale R4 answer in `expected_full.json`
- Reviewed and merged Sachin's PR #5, then recomputed all expected answers on my laptop from the raw file (all matched apart from R4)
- Ran all four experiments on the 40 questions (31, 36, 31 and 33 of 40) and the F2 re-run
- Wrote the final report (`docs/final_report.pdf`) apart from Sachin's held-out sections
- Code and report text were developed with an AI assistant; I ran every command, checked the numbers against the runs, and decided what to keep

**Something I can explain in detail:** why `run_sql` refuses a filter like `'charged-off'` instead of returning 0, and how we got there through the failed runs.

**Final project, something I can explain in detail:** why the value guard could not catch U1 ("How many loans defaulted?"): `Default` really exists (40 loans), so the filter is valid, but most people mean `Charged Off` (268,559 loans). Only strict mode, which forces the agent to see all nine statuses first, made it state its assumption.

## Sachin Muttu Baraddi (GitHub: SachinBaraddi)

**Main responsibility:** data and evaluation; new test cases and checking the results

- Set up the project on a second laptop using only the README; all tests and the demo passed (6 of 6, `run_20261117_192550`), showing the project runs on another machine
- Fixed the README: outdated test counts, when `ollama serve` is needed on Mac, `make_data.py` marked optional, and C7/C8 added to the test cases table
- Added two new test cases: C7 (date filter, average auto loan rate in 2023) and C8 (ranking, product with the highest default rate)
- Wrote the hand-checked answers for C7 and C8 in `expected_values.py` using plain Python on the CSV files, including a tie check for C8, and added both cases to `cases.py` with "why_chosen" lines and the default-rate definition
- Ran C7 and C8 three times each (3 of 3 passed for both)
- Fixed a bug in `db_tools.py` where the same invalid value used twice repeated the warning, and added 2 tests to `tests/test_tools.py` (26 of 26 passed)
- Code changes (C7/C8 functions, bug fix, new tests) were developed with an AI assistant; I ran them, checked the results against the data, and committed them
- Read and can explain `make_data.py`, `expected_values.py`, `cases.py` and `verify.py`
- Wrote REPORT.md Section 3, Section 4 for C3, C5, C6, C7 and C8, and Section 6, including three limitations of the verifier
- Replaced the README "Owner" column with "Who worked on it" so it matches this file


**Final project (real Lending Club data):**
- Reviewed and merged Swathi's PR #4 (checked the tests, the sample data and the evaluation runner)
- Set up the real dataset on my laptop (2,260,668 loans), built the database, and confirmed all 34 real-data tests pass
- Added 27 new held-out questions to `eval_questions.py` (40 in total, at least 6 per type), each with a "why" line
- Built traps into the questions: wording vs stored values ("renters" vs RENT, "10 or more years" vs "10+ years"), ambiguous terms with several accepted readings (late, homeowners, fully paid, home loans, bad loans), month-level dates (like D3 and D5, the same date trap that broke J2), zero results (loans over $50,000, January 2007), and questions the data cannot answer (age, rejected applications)
- Computed the hand-checked answers in plain Python on the raw file, for both the full data and the 20k sample (no ties), and checked that the 13 starter answers stayed unchanged
- Cross-checked 5 answers by hand in SQL (F5, J3, D3, R4, U6), all matching, plus SQL evidence for the 2 zero-result questions (largest loan $40,000; data starts in June 2007), saved in `docs/sql_crosscheck_sachin.txt`
- Kept the new questions unseen: did not run the real agent on them, only a load check with the fake model
- The questions and answer code were drafted with an AI assistant; I reviewed them, checked the answers against the data, and committed them
- The full-data answer for R4 was out of date after I added its two readings; Swathi recomputed it from the raw file and all other values matched
- Wrote the "Held-out test set" section of the final report
- Presented the held-out questions in the video


**Something I can explain in detail:** why C8 checks the default rate 7.85 and not just the name "auto", since auto also has the most defaults, so the name alone wouldn't prove the agent computed a rate.

**Something I can explain in detail (final project):** why F4 gives 1,965,358 instead of 748,005: `emp_length` is a text column, so SQLite compares `emp_length >= 10` as text ('10'), letter by letter; every value except '1 year' (and the empty ones) sorts after '10', so almost every loan matches, even '< 1 year'.


## Done together

- Reviewing each other's work through pull requests: Swathi reviewed and merged Sachin's pull request (#1); Sachin reviewed and merged Swathi's pull request (swathi-docs)
- Checking that the project runs on both laptops (6 of 6 on each), and the final 8-case run on the merged code (8 of 8)
- REPORT.md: each member wrote the sections listed above
- Preparing and presenting the demo together
- Final project: each of us worked on our own branch and the other reviewed and merged the pull request (Sachin merged #4, Swathi merged #5)
- Final report and video: each member wrote and presented their own part
