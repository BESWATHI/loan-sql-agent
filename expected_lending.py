"""
expected_lending.py - hand-checked answers for the final-project questions.

Owner: Sachin (evaluation). Framework set up by Swathi; Sachin extends and checks it.

These answers are computed in plain Python straight from the RAW Kaggle file
(data/raw/accepted_2007_to_2018Q4.csv.gz). No SQL, no database, no model.
It also parses the raw text itself (dates, rates, regions), so it checks our
loader (build_lending_db.py) as well as the agent.

How a question describes its answer (see eval_questions.py):
    "where":   a function row -> True/False   (which loans count)
    "measure": "count"                        number of loans
               ("avg", "int_rate")            average of a field
               ("sum", "loan_amnt")           total of a field
               ("rate", function)             % of the loans where function(row) is True
    "group_by": a field name (optional)       compute the measure per group
    "pick":     "max" or "min"                then keep the highest / lowest group
    "min_group_size": skip tiny groups (optional, for rankings)

All questions are computed in ONE pass over the 2.26 million rows (about a
minute) and saved to data/expected_<db>.json, so the evaluation does not need
the raw file again.

    python3 expected_lending.py            # full database
    python3 expected_lending.py --sample   # only the loans in the 20k sample
"""

import csv
import gzip
import json
import os
import sqlite3
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
RAW_FILE = os.path.join(HERE, "data", "raw", "accepted_2007_to_2018Q4.csv.gz")

MONTH_NUMBER = {"Jan": 1, "Feb": 2, "Mar": 3, "Apr": 4, "May": 5, "Jun": 6,
                "Jul": 7, "Aug": 8, "Sep": 9, "Oct": 10, "Nov": 11, "Dec": 12}

# US Census regions, written out independently of build_lending_db.py,
# so a mistake in the loader's states table would show up as a mismatch.
REGION_STATES = {
    "Northeast": "CT ME MA NH RI VT NJ NY PA",
    "Midwest": "IL IN MI OH WI IA KS MN MO NE ND SD",
    "South": "DE DC FL GA MD NC SC VA WV AL KY MS TN AR LA OK TX",
    "West": "AZ CO ID MT NV NM UT WY AK CA HI OR WA",
}
REGION_OF = {}
for region_name in REGION_STATES:
    for code in REGION_STATES[region_name].split():
        REGION_OF[code] = region_name


def number(text):
    try:
        return float(text)
    except (TypeError, ValueError):
        return None


def parse(raw):
    """Turn one raw CSV row into simple Python values. Returns None for the
    summary lines at the end of the file, which are not loans."""
    if not (raw.get("id") or "").strip().isdigit():
        return None
    amount = number(raw.get("loan_amnt"))
    if amount is None:
        return None
    month_text, _, year_text = (raw.get("issue_d") or "").partition("-")
    term_text = (raw.get("term") or "").strip().split(" ")[0]
    state = (raw.get("addr_state") or "").strip()
    return {
        "loan_id": int(raw["id"]),
        "loan_amnt": amount,
        "term_months": int(term_text) if term_text.isdigit() else None,
        "int_rate": number((raw.get("int_rate") or "").replace("%", "")),
        "grade": (raw.get("grade") or "").strip(),
        "sub_grade": (raw.get("sub_grade") or "").strip(),
        "emp_length": (raw.get("emp_length") or "").strip(),
        "home_ownership": (raw.get("home_ownership") or "").strip(),
        "annual_inc": number(raw.get("annual_inc")),
        "verification_status": (raw.get("verification_status") or "").strip(),
        "issue_year": int(year_text) if year_text.isdigit() else None,
        "issue_month_number": MONTH_NUMBER.get(month_text),
        "loan_status": (raw.get("loan_status") or "").strip(),
        "purpose": (raw.get("purpose") or "").strip(),
        "addr_state": state,
        "region": REGION_OF.get(state),
        "dti": number(raw.get("dti")),
        "fico_low": number(raw.get("fico_range_low")),
    }


class Tally:
    """Running totals for one measure (count, average, total or rate)."""

    def __init__(self, measure):
        self.measure = measure
        self.n = 0          # loans that matched "where"
        self.total = 0.0    # sum of the field (avg/sum)
        self.valued = 0     # loans where the field had a value (avg)
        self.hits = 0       # loans where the rate condition was true

    def add(self, row):
        self.n += 1
        if isinstance(self.measure, tuple) and self.measure[0] in ("avg", "sum"):
            value = row[self.measure[1]]
            if value is not None:
                self.total += value
                self.valued += 1
        elif isinstance(self.measure, tuple) and self.measure[0] == "rate":
            if self.measure[1](row):
                self.hits += 1

    def value(self):
        if self.measure == "count":
            return self.n
        kind = self.measure[0]
        if kind == "sum":
            return self.total
        if kind == "avg":
            return self.total / self.valued if self.valued else None
        if kind == "rate":
            return 100.0 * self.hits / self.n if self.n else None
        raise ValueError("unknown measure %r" % (self.measure,))


class Computation:
    """Everything needed to answer one spec (a question or one of its readings)."""

    def __init__(self, spec):
        self.spec = spec
        self.groups = {}
        self.overall = Tally(spec["measure"])

    def add(self, row):
        if not self.spec["where"](row):
            return
        field = self.spec.get("group_by")
        if field is None:
            self.overall.add(row)
            return
        key = row[field]
        if key in (None, ""):
            return
        if key not in self.groups:
            self.groups[key] = Tally(self.spec["measure"])
        self.groups[key].add(row)

    def result(self):
        digits = self.spec.get("round", 2)
        if self.spec.get("group_by") is None:
            value = self.overall.value()
            return {"value": None if value is None else round(value, digits), "loans": self.overall.n}
        minimum = self.spec.get("min_group_size", 1)
        table = {}
        for key in self.groups:
            tally = self.groups[key]
            if tally.n >= minimum and tally.value() is not None:
                table[key] = round(tally.value(), digits)
        ordered = sorted(table.items(), key=lambda item: item[1], reverse=(self.spec.get("pick") != "min"))
        best_key, best_value = ordered[0]
        tie = len(ordered) > 1 and ordered[1][1] == best_value
        return {"group": best_key, "value": best_value, "tie": tie,
                "loans": self.groups[best_key].n, "all": dict(ordered)}


def specs_of(question):
    """A question has one spec, or several 'options' (acceptable readings)."""
    if "options" in question:
        return [(question["id"] + "/" + option["label"], option) for option in question["options"]]
    if "measure" in question:
        return [(question["id"], question)]
    return []   # refusals, outages, unanswerable questions: nothing to compute


def compute(questions, only_ids=None, raw_file=RAW_FILE, progress=True):
    computations = {}
    for question in questions:
        for key, spec in specs_of(question):
            computations[key] = Computation(spec)
    started = time.time()
    rows = 0
    with gzip.open(raw_file, "rt", newline="", encoding="utf-8") as f:
        for raw in csv.DictReader(f):
            row = parse(raw)
            if row is None:
                continue
            if only_ids is not None and row["loan_id"] not in only_ids:
                continue
            rows += 1
            for key in computations:
                computations[key].add(row)
            if progress and rows % 500000 == 0:
                print("  checked %d loans (%.0f s)" % (rows, time.time() - started))
    results = {"_loans": rows}
    for key in computations:
        results[key] = computations[key].result()
    return results


def sample_ids(db_path):
    conn = sqlite3.connect("file:" + db_path + "?mode=ro", uri=True)
    try:
        return set(row[0] for row in conn.execute("SELECT loan_id FROM loans"))
    finally:
        conn.close()


def expected_path(db_name):
    return os.path.join(HERE, "data", "expected_%s.json" % db_name)


def main():
    import eval_questions
    sample = "--sample" in sys.argv
    db_name = "sample" if sample else "full"
    only = sample_ids(os.path.join(HERE, "data", "lending_sample.db")) if sample else None
    print("Computing hand-checked answers from the raw file (%s)..." % db_name)
    results = compute(eval_questions.QUESTIONS, only_ids=only)
    with open(expected_path(db_name), "w") as f:
        json.dump(results, f, indent=2, sort_keys=True)
    print("Loans checked: %d" % results["_loans"])
    for key in sorted(results):
        if key == "_loans":
            continue
        r = results[key]
        if "group" in r:
            print("  %-28s %s = %s%s" % (key, r["group"], r["value"], "  (TIE!)" if r["tie"] else ""))
        else:
            print("  %-28s %s" % (key, r["value"]))
    print("Saved:", expected_path(db_name))


if __name__ == "__main__":
    main()
