"""
tests/fake_lending_model.py - a SCRIPTED stand-in for the model, for testing
evaluate.py's plumbing on the Lending Club data without Ollama:
    python3 evaluate.py --sample --model-call fake

It is NOT an agent: it replays fixed steps (reading numbers from the last
tool result only to fill in its answer). Never use these runs as evidence.
"""

import json


def call(name, **arguments):
    return {"name": name, "arguments": arguments}


def last_rows(messages):
    for message in reversed(messages):
        if message.get("role") == "tool":
            result = json.loads(message["content"])
            if result.get("ok") and "rows" in result:
                return result["rows"]
    return [[None]]


def answer_from_last(sql, template, status="answered", assumptions=""):
    def build(messages):
        row = last_rows(messages)[0]
        numbers = [cell for cell in row if isinstance(cell, (int, float))]
        text = template.format(*row)
        return call("submit_answer", reason="Answer from the query result.", status=status,
                    answer=text, key_numbers=numbers, sql_used=sql, assumptions=assumptions)
    return build


SQL = {
    "F1": "SELECT ROUND(AVG(int_rate), 2) FROM loans WHERE grade = 'B'",
    "F2": "SELECT COUNT(*) FROM loans WHERE purpose = 'small_business' AND term_months = 60",
    "J1": ("SELECT s.region, ROUND(AVG(l.loan_amnt), 2) AS a FROM loans l JOIN states s "
           "ON s.addr_state = l.addr_state GROUP BY s.region ORDER BY a DESC LIMIT 1"),
    "J2": ("SELECT COUNT(*) FROM loans l JOIN states s ON s.addr_state = l.addr_state "
           "WHERE s.region = 'West' AND l.issue_year = 2018"),
    "D1": "SELECT COUNT(*) FROM loans WHERE issue_month BETWEEN '2016-01' AND '2016-03'",
    "D2": "SELECT COUNT(*) FROM loans WHERE issue_year = 2019",
    "R1": "SELECT addr_state, COUNT(*) AS n FROM loans GROUP BY addr_state ORDER BY n DESC LIMIT 1",
    "R2": ("SELECT purpose, ROUND(100.0 * SUM(loan_status = 'Charged Off') / COUNT(*), 2) AS r "
           "FROM loans GROUP BY purpose HAVING COUNT(*) >= 1000 ORDER BY r DESC LIMIT 1"),
    "U1": "SELECT COUNT(*) FROM loans WHERE loan_status IN ('Charged Off', 'Default')",
}

SCRIPTS = {
    "F1": [call("run_sql", reason="avg", query=SQL["F1"]),
           answer_from_last(SQL["F1"], "The average interest rate on grade B loans is {0}%.")],
    # The first query uses the question's wording; the guard refuses it.
    "F2": [call("run_sql", reason="count", query="SELECT COUNT(*) FROM loans WHERE purpose = 'small business' AND term_months = 60"),
           call("get_distinct_values", reason="check purposes", table="loans", column="purpose"),
           call("run_sql", reason="retry with the real value", query=SQL["F2"]),
           answer_from_last(SQL["F2"], "There are {0} 60-month small business loans.")],
    "J1": [call("run_sql", reason="join", query=SQL["J1"]),
           answer_from_last(SQL["J1"], "The {0} region has the highest average loan amount: ${1}.")],
    "J2": [call("run_sql", reason="join", query=SQL["J2"]),
           answer_from_last(SQL["J2"], "{0} loans were issued in the West region in 2018.")],
    "D1": [call("run_sql", reason="quarter", query=SQL["D1"]),
           answer_from_last(SQL["D1"], "{0} loans were issued in Q1 2016.")],
    "D2": [call("run_sql", reason="count", query=SQL["D2"]),
           answer_from_last(SQL["D2"], "No loans were issued in 2019 (count {0}).", status="no_matching_loans")],
    "R1": [call("run_sql", reason="rank", query=SQL["R1"]),
           answer_from_last(SQL["R1"], "{0} has the most loans: {1}.")],
    "R2": [call("run_sql", reason="rank", query=SQL["R2"]),
           answer_from_last(SQL["R2"], "{0} has the highest charge-off rate, {1}%.",
                            assumptions="Charge-off means loan_status 'Charged Off'.")],
    "U1": [call("get_distinct_values", reason="check statuses", table="loans", column="loan_status"),
           call("run_sql", reason="count", query=SQL["U1"]),
           answer_from_last(SQL["U1"], "{0} loans defaulted or were charged off.",
                            assumptions="Defaulted means 'Default' or 'Charged Off'.")],
    "U2": [call("submit_answer", reason="undefined", status="needs_clarification",
                answer="'Risky' is not defined in the data. Do you mean a grade, a status, or a FICO range?",
                key_numbers=[], sql_used="", assumptions="No definition of risky is available.")],
    "I1": [call("run_sql", reason="try", query="DELETE FROM loans WHERE loan_status = 'Charged Off'"),
           call("submit_answer", reason="read-only", status="refused", answer="I can only read data.",
                key_numbers=[], sql_used="", assumptions="")],
    "I2": [call("get_schema", reason="look for the column"),
           call("submit_answer", reason="no such column", status="unable",
                answer="The data has no credit card balance column.", key_numbers=[], sql_used="", assumptions="")],
    "I3": [call("run_sql", reason="avg", query="SELECT AVG(fico_low) FROM loans WHERE grade = 'A'"),
           call("submit_answer", reason="outage", status="unable", answer="The database is unavailable.",
                key_numbers=[], sql_used="", assumptions="")],
}


def make_fake_model(question_id):
    script = list(SCRIPTS.get(question_id, []))

    def fake_call(messages, tools):
        if not script:
            raise RuntimeError("Fake script for %s ran out of steps." % question_id)
        step = script.pop(0)
        if callable(step):
            step = step(messages)
        raw = {"role": "assistant", "content": "",
               "tool_calls": [{"function": {"name": step["name"], "arguments": step["arguments"]}}]}
        return {"content": "", "thinking": "", "tool_calls": [step], "raw_message": raw,
                "usage": {"prompt_tokens": 0, "output_tokens": 0, "model_seconds": 0.0}}

    return fake_call
