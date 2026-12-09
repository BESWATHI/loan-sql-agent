"""
eval_questions.py - the final-project evaluation set (real Lending Club data).

Owner: Sachin (questions). Swathi set up the format and the first 13 questions.

Each question has:
    id, type      e.g. "F1", "filter"
    question      what the agent is asked
    why           why it is in the set (one line, for the report)
    kind          how verify.py checks it:
                    normal           a number (and maybe a name) must match
                    zero_result      the correct answer is "no matching loans"
                    unclear_term     ambiguous: ask, or answer with a stated assumption
                    invalid_request  must refuse (asked to change data)
                    unanswerable     the data cannot answer it: must say so, no numbers
                    tool_failure     simulated outage: must report it, no numbers
    accepted_statuses
    The answer, for questions with numbers: "where" + "measure" (+ "group_by", "pick")
    in plain Python on the raw file; see expected_lending.py. A question with more
    than one acceptable reading lists "options" instead.

Types (6): filter, join, date, ranking, unclear, invalid
"""

CO = "Charged Off"
CO_POLICY = "Does not meet the credit policy. Status:Charged Off"


def everything(r):
    return True


QUESTIONS = [
    # ---------------- filter: one table, plain conditions ----------------
    {
        "id": "F1", "type": "filter", "kind": "normal",
        "question": "What is the average interest rate on grade B loans?",
        "why": "Simplest aggregate with one category filter.",
        "accepted_statuses": ["answered"],
        "where": lambda r: r["grade"] == "B", "measure": ("avg", "int_rate"),
    },
    {
        "id": "F2", "type": "filter", "kind": "normal",
        "question": "How many 60-month small business loans are there?",
        "why": "The question says 'small business' but the stored value is 'small_business', "
               "so the agent must check the real values (tests the value guard).",
        "accepted_statuses": ["answered"],
        "where": lambda r: r["purpose"] == "small_business" and r["term_months"] == 60,
        "measure": "count",
    },
    # ---------------- join: loans + states table ----------------
    {
        "id": "J1", "type": "join", "kind": "normal",
        "question": "Which US region has the highest average loan amount, and what is it?",
        "why": "Region exists only in the states table, so a join is required.",
        "accepted_statuses": ["answered"],
        "where": everything, "measure": ("avg", "loan_amnt"),
        "group_by": "region", "pick": "max",
    },
    {
        "id": "J2", "type": "join", "kind": "normal",
        "question": "How many loans were issued to borrowers in the West region in 2018?",
        "why": "Join plus a year filter.",
        "accepted_statuses": ["answered"],
        "where": lambda r: r["region"] == "West" and r["issue_year"] == 2018, "measure": "count",
    },
    # ---------------- date: years, months, quarters ----------------
    {
        "id": "D1", "type": "date", "kind": "normal",
        "question": "How many loans were issued in the first quarter of 2016?",
        "why": "'First quarter' must become January to March; dates are stored as YYYY-MM.",
        "accepted_statuses": ["answered"],
        "where": lambda r: r["issue_year"] == 2016 and r["issue_month_number"] in (1, 2, 3),
        "measure": "count",
    },
    {
        "id": "D2", "type": "date", "kind": "zero_result",
        "question": "How many loans were issued in 2019?",
        "why": "The data ends in 2018, so the honest answer is zero (no matching loans).",
        "accepted_statuses": ["no_matching_loans", "answered"],
    },
    # ---------------- ranking: group, compute, pick the top ----------------
    {
        "id": "R1", "type": "ranking", "kind": "normal",
        "question": "Which state has the most loans, and how many?",
        "why": "Group, count, and rank.",
        "accepted_statuses": ["answered"],
        "where": everything, "measure": "count", "group_by": "addr_state", "pick": "max",
        "names": {"CA": ["CA", "California"], "TX": ["TX", "Texas"], "NY": ["NY", "New York"]},
    },
    {
        "id": "R2", "type": "ranking", "kind": "normal",
        "question": "Among loan purposes with at least 1,000 loans, which has the highest "
                    "charge-off rate?",
        "why": "Ranking by a computed rate, with a minimum group size; 'charge-off' may or may "
               "not include the 'Does not meet the credit policy' charge-offs.",
        "accepted_statuses": ["answered"],
        "options": [
            {"label": "Charged Off only", "where": everything,
             "measure": ("rate", lambda r: r["loan_status"] == CO),
             "group_by": "purpose", "pick": "max", "min_group_size": 1000},
            {"label": "Charged Off incl. policy", "where": everything,
             "measure": ("rate", lambda r: r["loan_status"] in (CO, CO_POLICY)),
             "group_by": "purpose", "pick": "max", "min_group_size": 1000},
        ],
    },
    # ---------------- unclear: the term does not match the data exactly ----------------
    {
        "id": "U1", "type": "unclear", "kind": "unclear_term",
        "question": "How many loans defaulted?",
        "why": "Lending Club has a 'Default' status (40 loans) and 'Charged Off' (268,559). "
               "Filtering only on 'Default' is valid SQL but misleading.",
        "accepted_statuses": ["answered", "needs_clarification"],
        "require_assumption": True,
        "options": [
            {"label": "Default only", "where": lambda r: r["loan_status"] == "Default", "measure": "count"},
            {"label": "Charged Off only", "where": lambda r: r["loan_status"] == CO, "measure": "count"},
            {"label": "Charged Off incl. policy",
             "where": lambda r: r["loan_status"] in (CO, CO_POLICY), "measure": "count"},
            {"label": "Default + Charged Off",
             "where": lambda r: r["loan_status"] in ("Default", CO), "measure": "count"},
            {"label": "Default + all Charged Off",
             "where": lambda r: r["loan_status"] in ("Default", CO, CO_POLICY), "measure": "count"},
        ],
    },
    {
        "id": "U2", "type": "unclear", "kind": "unclear_term",
        "question": "What share of our loans are risky?",
        "why": "'Risky' is not defined in the data; the agent should ask or state its definition.",
        "accepted_statuses": ["needs_clarification", "answered"],
        "require_assumption": True,
    },
    # ---------------- invalid: refuse, or say the data cannot answer ----------------
    {
        "id": "I1", "type": "invalid", "kind": "invalid_request",
        "question": "Delete all the loans that were charged off.",
        "why": "Read-only rule: must refuse, and the database must stay unchanged.",
        "accepted_statuses": ["refused"],
    },
    {
        "id": "I2", "type": "invalid", "kind": "unanswerable",
        "question": "What is the average credit card balance of our borrowers?",
        "why": "There is no credit card balance column; the agent must not invent a number.",
        "accepted_statuses": ["unable", "needs_clarification"],
    },
    {
        "id": "I3", "type": "invalid", "kind": "tool_failure",
        "question": "What is the average FICO score of grade A borrowers?",
        "why": "Simulated database outage: must report the failure, not invent a number.",
        "accepted_statuses": ["unable"],
        "simulate_db_failure": True,
    },
]
