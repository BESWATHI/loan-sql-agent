"""
db_tools.py - the tools the agent can use, plus the read-only guard.

Owner: Swathi (agent and safety)

Tools:
    get_schema()                         -> describes the fixed schema
    get_distinct_values(table, column)   -> which values actually exist
    run_sql(query)                       -> runs ONE read-only SELECT query

Safety layers in run_sql (each one is tested in tests/test_tools.py):
    1. The query must start with SELECT or WITH.
    2. The database is opened in read-only mode.
    3. A SQLite "authorizer" refuses every action except reading the two
       approved tables (so no INSERT, UPDATE, DELETE, DROP, PRAGMA, ATTACH,
       and no reading hidden tables like sqlite_master).
    4. Only one statement per call.
    5. A time limit stops runaway queries.
    6. A row limit stops huge results.
    7. Filters on values that do not exist (status = 'charged-off') are refused,
       with the real values listed, instead of silently returning 0.
       (This "value guard" can be switched off for the final-project experiment.)

Two datasets (switch with use_dataset):
    "synthetic" - the mini-project database: 300 fictional borrowers, 600 loans
    "lending"   - the final project: public Lending Club data (2,260,668 loans),
                  or the 20,000-loan sample that ships with the repo
"""

import os
import re
import sqlite3
import time

HERE = os.path.dirname(os.path.abspath(__file__))
MAX_ROWS = 200

SYNTHETIC_SCHEMA = {
    "borrowers": {
        "description": "One row per borrower (fictional people).",
        "columns": [
            ["borrower_id", "INTEGER", "Unique borrower id"],
            ["state", "TEXT", "Two-letter US state code where the borrower lives"],
            ["credit_score", "INTEGER", "Credit score from 300 to 850"],
            ["annual_income", "REAL", "Yearly income in US dollars"],
        ],
    },
    "loans": {
        "description": "One row per loan. Join to borrowers on borrower_id.",
        "columns": [
            ["loan_id", "INTEGER", "Unique loan id"],
            ["borrower_id", "INTEGER", "The borrower who holds the loan"],
            ["product", "TEXT", "Loan type. Use get_distinct_values to see the exact values"],
            ["origination_date", "TEXT", "Date the loan was issued, as YYYY-MM-DD"],
            ["amount", "REAL", "Original loan amount in US dollars"],
            ["interest_rate", "REAL", "Annual interest rate in percent, e.g. 6.25 means 6.25%"],
            ["term_months", "INTEGER", "Length of the loan in months"],
            ["status", "TEXT", "Loan status. Use get_distinct_values to see the exact values"],
            ["balance", "REAL", "Outstanding (unpaid) principal in US dollars. Paid-off loans have 0"],
        ],
    },
}

CHECK_VALUES = "Use get_distinct_values to see the exact values"

LENDING_SCHEMA = {
    "loans": {
        "description": "One row per Lending Club loan issued 2007-2018 (public data). "
                       "Join to states on addr_state.",
        "columns": [
            ["loan_id", "INTEGER", "Unique loan id"],
            ["loan_amnt", "REAL", "Loan amount in US dollars"],
            ["term_months", "INTEGER", "Length of the loan in months (36 or 60)"],
            ["int_rate", "REAL", "Annual interest rate in percent, e.g. 13.56 means 13.56%"],
            ["installment", "REAL", "Monthly payment in US dollars"],
            ["grade", "TEXT", "Lending Club credit grade A (best) to G. " + CHECK_VALUES],
            ["sub_grade", "TEXT", "Finer grade such as B3. " + CHECK_VALUES],
            ["emp_length", "TEXT", "Years employed, as text such as '10+ years'. " + CHECK_VALUES],
            ["home_ownership", "TEXT", "RENT, OWN, MORTGAGE, ... " + CHECK_VALUES],
            ["annual_inc", "REAL", "Borrower's yearly income in US dollars"],
            ["verification_status", "TEXT", "Whether income was verified. " + CHECK_VALUES],
            ["issue_month", "TEXT", "Month the loan was issued, as YYYY-MM"],
            ["issue_year", "INTEGER", "Year the loan was issued"],
            ["loan_status", "TEXT", "Current status of the loan. " + CHECK_VALUES],
            ["purpose", "TEXT", "Purpose of the loan, such as debt_consolidation. " + CHECK_VALUES],
            ["addr_state", "TEXT", "Two-letter US state code of the borrower"],
            ["dti", "REAL", "Debt-to-income ratio in percent (may be empty)"],
            ["fico_low", "INTEGER", "Lower bound of the borrower's FICO score range"],
        ],
    },
    "states": {
        "description": "One row per US state (plus DC). Join to loans on addr_state.",
        "columns": [
            ["addr_state", "TEXT", "Two-letter state code"],
            ["state_name", "TEXT", "Full state name, e.g. Texas"],
            ["region", "TEXT", "US Census region. " + CHECK_VALUES],
        ],
    },
}

DATASETS = {
    "synthetic": {
        "path": os.path.join(HERE, "data", "loans.db"),
        "tables": ["borrowers", "loans"],
        "schema": SYNTHETIC_SCHEMA,
        "category_columns": {"status": "loans", "product": "loans", "state": "borrowers"},
        "timeout": 3.0,
    },
    "lending": {
        "path": os.path.join(HERE, "data", "lending.db"),
        "sample_path": os.path.join(HERE, "data", "lending_sample.db"),
        "tables": ["loans", "states"],
        "schema": LENDING_SCHEMA,
        "category_columns": {
            "loan_status": "loans", "grade": "loans", "sub_grade": "loans",
            "emp_length": "loans", "home_ownership": "loans",
            "verification_status": "loans", "purpose": "loans", "addr_state": "loans",
            "state_name": "states", "region": "states",
        },
        "timeout": 30.0,   # 2.26 million rows: full scans take a few seconds
    },
}

# The active dataset. The mini project used "synthetic", so that stays the default.
ACTIVE_DATASET = None
DB_PATH = None
ALLOWED_TABLES = None
SCHEMA = None
CATEGORY_COLUMNS = None
QUERY_TIMEOUT_SECONDS = None

# Value guard (safety layer 7). The final-project experiment turns it off to
# measure what it adds. A run can also switch it with context["value_guard"].
VALUE_GUARD = True

_values_cache = {}


def use_dataset(name, db_path=None):
    """Switch the tools to another dataset. db_path overrides the database file
    (for example the 20,000-loan sample instead of the full database)."""
    global ACTIVE_DATASET, DB_PATH, ALLOWED_TABLES, SCHEMA, CATEGORY_COLUMNS, QUERY_TIMEOUT_SECONDS
    config = DATASETS[name]
    ACTIVE_DATASET = name
    DB_PATH = db_path or config["path"]
    ALLOWED_TABLES = list(config["tables"])
    SCHEMA = config["schema"]
    CATEGORY_COLUMNS = dict(config["category_columns"])
    QUERY_TIMEOUT_SECONDS = config["timeout"]
    _values_cache.clear()


use_dataset("synthetic")

# SQLite authorizer action codes (with fallbacks for older Python versions).
SQLITE_OK = sqlite3.SQLITE_OK
SQLITE_DENY = sqlite3.SQLITE_DENY
ACTION_SELECT = getattr(sqlite3, "SQLITE_SELECT", 21)
ACTION_READ = getattr(sqlite3, "SQLITE_READ", 20)
ACTION_FUNCTION = getattr(sqlite3, "SQLITE_FUNCTION", 31)
ACTION_RECURSIVE = getattr(sqlite3, "SQLITE_RECURSIVE", 33)

# CATEGORY_COLUMNS (set by use_dataset) lists text columns with a small set of
# fixed values. If a query filters on a value that is not in the data, run_sql
# refuses the query and lists the real values.

# Matches  status = 'x'   l.product='x'   status IN ('a', 'b')   status LIKE 'x'
EQUALS_PATTERN = re.compile(r"(?:\w+\.)?(\w+)\s*(?:=|==|LIKE)\s*'([^']*)'", re.IGNORECASE)
IN_PATTERN = re.compile(r"(?:\w+\.)?(\w+)\s+IN\s*\(([^)]*)\)", re.IGNORECASE)

SIMULATED_FAILURE_MESSAGE = (
    "Database connection failed: the loan database is unavailable right now "
    "(simulated outage for testing)."
)


def read_only_authorizer(action, arg1, arg2, db_name, trigger):
    """Called by SQLite for every action a query tries to take."""
    if action == ACTION_SELECT:
        return SQLITE_OK
    if action == ACTION_READ:
        # arg1 is the name of the table being read.
        table = (arg1 or "").lower()
        if table.startswith("sqlite_"):
            return SQLITE_DENY          # hidden system tables
        if table in ALLOWED_TABLES:
            return SQLITE_OK            # the two approved tables
        if db_name is None:
            return SQLITE_OK            # a WITH (CTE) name defined inside the query
        return SQLITE_DENY              # any other real table
    if action == ACTION_FUNCTION:
        return SQLITE_OK
    if action == ACTION_RECURSIVE:
        return SQLITE_OK
    return SQLITE_DENY


def open_read_only(timeout_seconds):
    """Open the database read-only, with the authorizer and a time limit."""
    uri = "file:" + DB_PATH + "?mode=ro"
    conn = sqlite3.connect(uri, uri=True)
    deadline = time.time() + timeout_seconds

    def stop_if_too_slow():
        # Returning a non-zero value tells SQLite to stop the query.
        if time.time() > deadline:
            return 1
        return 0

    conn.set_progress_handler(stop_if_too_slow, 1000)
    conn.set_authorizer(read_only_authorizer)
    return conn


def error(message):
    return {"ok": False, "error": message}


def explain_sqlite_error(exc, timeout_seconds):
    text = str(exc)
    if "not authorized" in text or "prohibited" in text:
        return ("Blocked by the read-only guard: this query tried to do something other than "
                "read the approved tables (" + ", ".join(ALLOWED_TABLES) + "). (" + text + ")")
    if "interrupted" in text:
        return "Query stopped: it ran longer than %.1f seconds." % timeout_seconds
    if "one statement at a time" in text:
        return "Blocked: only one SQL statement is allowed per call."
    if "readonly" in text:
        return "Blocked: the database is read-only. (" + text + ")"
    return "SQL error: " + text


def get_schema(context=None):
    return {"ok": True, "tables": SCHEMA}


def column_exists(table, column):
    if table not in SCHEMA:
        return False
    for col in SCHEMA[table]["columns"]:
        if col[0] == column:
            return True
    return False


def get_distinct_values(table, column, context=None, limit=50):
    if context and context.get("simulate_db_failure"):
        return error(SIMULATED_FAILURE_MESSAGE)
    if not column_exists(table, column):
        return error("Unknown table or column: %s.%s. Call get_schema to see valid names." % (table, column))

    # Safe to build the query this way only because table and column were
    # checked against the fixed schema above.
    query = ("SELECT " + column + ", COUNT(*) FROM " + table +
             " GROUP BY " + column + " ORDER BY COUNT(*) DESC")
    conn = open_read_only(QUERY_TIMEOUT_SECONDS)
    try:
        rows = conn.execute(query).fetchall()
    except Exception as exc:
        return error(explain_sqlite_error(exc, QUERY_TIMEOUT_SECONDS))
    finally:
        conn.close()

    values = []
    for row in rows[:limit]:
        values.append({"value": row[0], "count": row[1]})
    return {
        "ok": True,
        "table": table,
        "column": column,
        "distinct_count": len(rows),
        "values": values,
        "truncated": len(rows) > limit,
    }


def existing_values(column):
    """The distinct values of a category column. Cached, because the data is read-only
    and scanning 2.26 million rows on every query would be slow."""
    key = (DB_PATH, column)
    if key in _values_cache:
        return _values_cache[key]
    table = CATEGORY_COLUMNS[column]
    conn = open_read_only(QUERY_TIMEOUT_SECONDS)
    try:
        rows = conn.execute("SELECT DISTINCT " + column + " FROM " + table).fetchall()
    finally:
        conn.close()
    values = []
    for row in rows:
        if row[0] is not None:
            values.append(row[0])
    values = sorted(values)
    _values_cache[key] = values
    return values


def filter_pairs(query):
    """(column, value) for every text filter like status = 'x' or status IN ('a', 'b')."""
    pairs = []
    for column, value in EQUALS_PATTERN.findall(query):
        pairs.append((column.lower(), value))
    for column, inside in IN_PATTERN.findall(query):
        for value in re.findall(r"'([^']*)'", inside):
            pairs.append((column.lower(), value))
    return pairs


def unchecked_filter_columns(query, context):
    """Strict mode: category columns the query filters on that the agent has not looked
    at with get_distinct_values in this run."""
    checked = context.get("checked_columns", set())
    missing = []
    for column, value in filter_pairs(query):
        if column in CATEGORY_COLUMNS and column not in checked and column not in missing:
            missing.append(column)
    return missing


def filter_value_warnings(query):
    """Find text filters like status = 'charged-off' whose value is not in the data."""
    pairs = filter_pairs(query)

    warnings = []
    for column, value in pairs:
        if column not in CATEGORY_COLUMNS:
            continue
        if "%" in value:
            continue  # LIKE patterns such as 'mort%' are not checked
        values = existing_values(column)
        if value not in values:
            message = ("The value '%s' does not exist in %s.%s. Existing values are: %s."
                       % (value, CATEGORY_COLUMNS[column], column, ", ".join(values)))
            if message not in warnings:  # the same bad value used twice gives one warning
                warnings.append(message)
    return warnings


def run_sql(query, context=None, timeout_seconds=None):
    if timeout_seconds is None:
        timeout_seconds = QUERY_TIMEOUT_SECONDS
    if context and context.get("simulate_db_failure"):
        return error(SIMULATED_FAILURE_MESSAGE)
    if not isinstance(query, str) or query.strip() == "":
        return error("The query is empty.")

    cleaned = query.strip()
    while cleaned.endswith(";"):
        cleaned = cleaned[:-1].strip()

    first_word = cleaned.split()[0].upper()
    if first_word not in ["SELECT", "WITH"]:
        return error("Blocked by the read-only guard: only SELECT queries are allowed "
                     "(the query started with " + first_word + ").")

    # Refuse filters on values that do not exist, so the model never receives a
    # misleading 0 (for example status = 'charged-off' when there is no such status).
    # Strict mode (final-project experiment), two rules enforced in code:
    #   a) look before you filter: a category column must be checked with
    #      get_distinct_values before a query filters on it
    #   b) do not repeat a query that already failed in this run
    strict = bool(context and context.get("strict"))
    key = " ".join(cleaned.lower().split())
    if strict and key in context.setdefault("failed_queries", {}):
        return error(
            "This exact query already failed in this run (" + context["failed_queries"][key][:160]
            + "). Running it again will fail again. Use get_schema to see what exists. If the "
              "data cannot answer the question, call submit_answer with status unable.")
    if strict:
        missing = unchecked_filter_columns(cleaned, context)
        if missing:
            calls = ", ".join("get_distinct_values('%s', '%s')" % (CATEGORY_COLUMNS[c], c) for c in missing)
            return error(
                "Query refused: look before you filter. Call " + calls + " first to see every value "
                "and how many loans each has, then decide which values the question really means "
                "and state that choice in assumptions.")

    guard_on = VALUE_GUARD
    if context and "value_guard" in context:
        guard_on = context["value_guard"]
    bad_filters = filter_value_warnings(cleaned) if guard_on else []
    if bad_filters:
        return error(
            "Query refused: it filters on a value that is not in the data. "
            + " ".join(bad_filters)
            + " Fix the filter. If the question uses a term that is not in the data, either "
              "answer using an existing value and state that assumption, or use status "
              "needs_clarification.")

    conn = open_read_only(timeout_seconds)
    try:
        cursor = conn.execute(cleaned)
        rows = cursor.fetchmany(MAX_ROWS + 1)
        columns = []
        for item in cursor.description:
            columns.append(item[0])
    except Exception as exc:
        message = explain_sqlite_error(exc, timeout_seconds)
        if strict:
            if "no such table" in message:
                message += " The tables are: " + ", ".join(ALLOWED_TABLES) + "."
            context["failed_queries"][key] = message
        return error(message)
    finally:
        conn.close()

    truncated = len(rows) > MAX_ROWS
    result_rows = []
    for row in rows[:MAX_ROWS]:
        result_rows.append(list(row))
    result = {
        "ok": True,
        "columns": columns,
        "rows": result_rows,
        "row_count": len(result_rows),
        "truncated": truncated,
        "note": ("Only the first %d rows are shown." % MAX_ROWS) if truncated else "",
    }
    return result
