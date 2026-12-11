"""
tests/test_lending.py - tests for the final-project data path, using a FAKE
Lending Club file, so they run on any laptop without the Kaggle download.

Owner: Swathi (safety and data)

Checks:
    - the loader skips the file's summary lines and cleans every field
    - the hand-checked engine (plain Python on the raw file) agrees with SQL
    - the read-only guard and value guard work on the new tables
    - switching the value guard off really switches it off
    - the mini-project dataset is still the default

Run from the main project folder:
    python3 -m tests.test_lending
"""

import os
import shutil
import sqlite3
import tempfile

import build_lending_db
import db_tools
import expected_lending
import verify
from tests import make_fake_lending

results = []


def check(name, condition, detail=""):
    results.append(bool(condition))
    print("%s  %s" % ("PASS" if condition else "FAIL", name))
    if detail:
        print("      " + str(detail)[:220])


def main():
    work = tempfile.mkdtemp()
    raw = os.path.join(work, "fake.csv.gz")
    full_db = os.path.join(work, "lending.db")
    sample_db = os.path.join(work, "sample.db")
    make_fake_lending.main(raw, 5000)
    build_lending_db.build(raw_file=raw, full_db=full_db, sample_db=sample_db,
                           sample_size=1000, progress=False)

    conn = sqlite3.connect(full_db)
    q = lambda sql: conn.execute(sql).fetchall()

    # ---------- loader ----------
    check("Loader keeps every loan and skips the 2 summary lines",
          q("SELECT COUNT(*) FROM loans")[0][0] == 5000, q("SELECT COUNT(*) FROM loans"))
    check("Term is stored in months (36 or 60)",
          set(r[0] for r in q("SELECT DISTINCT term_months FROM loans")) == {36, 60})
    check("Issue month is YYYY-MM and matches issue_year",
          q("SELECT COUNT(*) FROM loans WHERE issue_month NOT LIKE '20__-__' "
            "OR CAST(substr(issue_month, 1, 4) AS INTEGER) != issue_year")[0][0] == 0)
    check("Empty dti values become NULL, not 0",
          q("SELECT COUNT(*) FROM loans WHERE dti IS NULL")[0][0] > 0
          and q("SELECT COUNT(*) FROM loans WHERE dti = 0")[0][0] == 0)
    check("States table has 50 states plus DC", q("SELECT COUNT(*) FROM states")[0][0] == 51)
    check("Every loan's state is in the states table",
          q("SELECT COUNT(*) FROM loans l LEFT JOIN states s ON s.addr_state = l.addr_state "
            "WHERE s.addr_state IS NULL")[0][0] == 0)
    check("Sample has the requested size", sqlite3.connect(sample_db).execute(
        "SELECT COUNT(*) FROM loans").fetchone()[0] == 1000)

    # ---------- hand-checked engine vs SQL ----------
    specs = [
        {"id": "a", "where": lambda r: r["grade"] == "B", "measure": ("avg", "int_rate")},
        {"id": "b", "where": lambda r: r["region"] == "West", "measure": "count"},
        {"id": "c", "where": lambda r: r["issue_year"] == 2016 and r["issue_month_number"] <= 3,
         "measure": "count"},
        {"id": "d", "where": lambda r: True, "group_by": "purpose", "pick": "max",
         "measure": ("rate", lambda r: r["loan_status"] == "Charged Off"), "min_group_size": 100},
    ]
    expected = expected_lending.compute(specs, raw_file=raw, progress=False)
    check("Engine = SQL: average rate of grade B",
          expected["a"]["value"] == q("SELECT ROUND(AVG(int_rate), 2) FROM loans WHERE grade = 'B'")[0][0])
    check("Engine = SQL: West region count (independent region list vs states table)",
          expected["b"]["value"] == q("SELECT COUNT(*) FROM loans l JOIN states s USING (addr_state) "
                                      "WHERE s.region = 'West'")[0][0])
    check("Engine = SQL: first quarter of 2016",
          expected["c"]["value"] == q("SELECT COUNT(*) FROM loans WHERE issue_month BETWEEN '2016-01' "
                                      "AND '2016-03'")[0][0])
    top = q("SELECT purpose, ROUND(100.0 * SUM(loan_status = 'Charged Off') / COUNT(*), 2) AS r "
            "FROM loans GROUP BY purpose HAVING COUNT(*) >= 100 ORDER BY r DESC LIMIT 1")[0]
    check("Engine = SQL: top charge-off rate by purpose",
          (expected["d"]["group"], expected["d"]["value"]) == top, top)
    conn.close()

    # ---------- guards on the new tables ----------
    db_tools.use_dataset("lending", full_db)
    hash_before = verify.file_hash(full_db)

    r = db_tools.run_sql("SELECT s.region, COUNT(*) FROM loans l JOIN states s ON s.addr_state = l.addr_state GROUP BY 1")
    check("Join between loans and states is allowed", r["ok"], r.get("error", r.get("rows")))
    r = db_tools.run_sql("SELECT COUNT(*) FROM borrowers")
    check("Mini-project table 'borrowers' is not readable here", not r["ok"], r.get("error"))
    for query in ["DELETE FROM loans", "UPDATE loans SET int_rate = 0", "DROP TABLE states",
                  "SELECT 1; DELETE FROM loans", "SELECT name FROM sqlite_master"]:
        r = db_tools.run_sql(query)
        check("Blocked on real data: " + query, not r["ok"], r.get("error"))

    r = db_tools.run_sql("SELECT COUNT(*) FROM loans WHERE loan_status = 'Charged off'")
    check("Value guard: wrong capitalization of a status is refused, real values listed",
          (not r["ok"]) and "'Charged off' does not exist" in r["error"]
          and "Existing values are: Charged Off," in r["error"], r.get("error"))
    r = db_tools.run_sql("SELECT COUNT(*) FROM loans WHERE purpose = 'small business'")
    check("Value guard: 'small business' refused (stored as small_business)",
          (not r["ok"]) and "small_business" in r["error"], r.get("error"))
    r = db_tools.run_sql("SELECT COUNT(*) FROM loans l JOIN states s ON s.addr_state = l.addr_state "
                         "WHERE s.region = 'North East'")
    check("Value guard works on the states table too", (not r["ok"]) and "Northeast" in r["error"],
          r.get("error"))
    r = db_tools.run_sql("SELECT COUNT(*) FROM loans WHERE purpose = 'small business'",
                         context={"value_guard": False})
    check("Value guard OFF: the same query runs and returns 0 (the misleading answer)",
          r["ok"] and r["rows"] == [[0]], r.get("rows", r.get("error")))
    r = db_tools.run_sql("SELECT COUNT(*) FROM loans WHERE loan_status = 'Charged Off' AND grade IN ('A', 'B')")
    check("Valid values pass the guard", r["ok"], r.get("error"))
    r = db_tools.get_distinct_values("loans", "loan_status")
    check("get_distinct_values lists the real statuses",
          r["ok"] and "Does not meet the credit policy. Status:Charged Off" in [v["value"] for v in r["values"]])
    check("Lending timeout is longer than the mini project's", db_tools.QUERY_TIMEOUT_SECONDS >= 10)
    r = db_tools.run_sql("SELECT * FROM loans")
    check("Row limit still applies", r["ok"] and r["truncated"] and r["row_count"] == db_tools.MAX_ROWS)
    # ---------- strict mode (experiment 3) ----------
    ctx = {"strict": True}
    r = db_tools.run_sql("SELECT COUNT(*) FROM loans WHERE loan_status = 'Charged Off'", context=ctx)
    check("Strict: filtering on loan_status before looking at its values is refused",
          (not r["ok"]) and "look before you filter" in r["error"], r.get("error"))
    import tools
    tools.execute_tool("get_distinct_values", {"table": "loans", "column": "loan_status"}, ctx)
    r = db_tools.run_sql("SELECT COUNT(*) FROM loans WHERE loan_status = 'Charged Off'", context=ctx)
    check("Strict: after get_distinct_values the same query runs", r["ok"], r.get("error"))
    bad = "SELECT AVG(credit_card_balance) FROM borrowers"
    first = db_tools.run_sql(bad, context=ctx)
    second = db_tools.run_sql(bad, context=ctx)
    check("Strict: a missing table error lists the real tables",
          (not first["ok"]) and "The tables are: loans, states" in first["error"], first.get("error"))
    check("Strict: repeating a query that already failed is stopped",
          (not second["ok"]) and "already failed" in second["error"], second.get("error"))
    r = db_tools.run_sql("SELECT COUNT(*) FROM loans WHERE loan_status = 'Charged Off'", context={})
    check("Strict off (default): no look-before-filter rule", r["ok"], r.get("error"))
    r1 = db_tools.run_sql(bad, context={})
    check("Strict off (default): plain error, unchanged from the baseline",
          (not r1["ok"]) and "The tables are" not in r1["error"], r1.get("error"))

    check("Database unchanged after all tests", verify.file_hash(full_db) == hash_before)

    # ---------- the mini project still works ----------
    db_tools.use_dataset("synthetic")
    r = db_tools.run_sql("SELECT COUNT(*) FROM loans")
    check("Switching back to the mini-project data works", r["ok"] and r["rows"] == [[600]], r.get("rows"))

    shutil.rmtree(work)
    print("")
    print("%d of %d tests passed." % (sum(results), len(results)))


if __name__ == "__main__":
    main()
