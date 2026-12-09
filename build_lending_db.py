"""
build_lending_db.py - loads the public Lending Club data into SQLite.

Owner: Swathi (data)

Source: Kaggle "All Lending Club loan data" by Nathan George (wordsforthewise),
license CC0 Public Domain. File used: accepted_2007_to_2018Q4.csv.gz
Put it in data/raw/ (it is too big for GitHub, see README).

Uses only the Python standard library (csv, gzip, sqlite3).

Creates:
    data/lending.db          full database (about 2.26 million loans), not in GitHub
    data/lending_sample.db   small sample (20,000 loans, fixed seed), in GitHub

Tables:
    loans   one row per loan (the columns we need, cleaned)
    states  state code -> state name and US Census region (for join questions)

Run:
    python3 build_lending_db.py            # builds both databases
    python3 build_lending_db.py --sample   # builds only the sample (fast)
"""

import csv
import gzip
import os
import random
import sqlite3
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
RAW_FILE = os.path.join(HERE, "data", "raw", "accepted_2007_to_2018Q4.csv.gz")
FULL_DB = os.path.join(HERE, "data", "lending.db")
SAMPLE_DB = os.path.join(HERE, "data", "lending_sample.db")
SAMPLE_SIZE = 20000
SAMPLE_SEED = 7374

MONTHS = {"Jan": "01", "Feb": "02", "Mar": "03", "Apr": "04", "May": "05", "Jun": "06",
          "Jul": "07", "Aug": "08", "Sep": "09", "Oct": "10", "Nov": "11", "Dec": "12"}

# state code -> (name, Census region)
STATES = {
    "AL": ("Alabama", "South"), "AK": ("Alaska", "West"), "AZ": ("Arizona", "West"),
    "AR": ("Arkansas", "South"), "CA": ("California", "West"), "CO": ("Colorado", "West"),
    "CT": ("Connecticut", "Northeast"), "DE": ("Delaware", "South"),
    "DC": ("District of Columbia", "South"), "FL": ("Florida", "South"),
    "GA": ("Georgia", "South"), "HI": ("Hawaii", "West"), "ID": ("Idaho", "West"),
    "IL": ("Illinois", "Midwest"), "IN": ("Indiana", "Midwest"), "IA": ("Iowa", "Midwest"),
    "KS": ("Kansas", "Midwest"), "KY": ("Kentucky", "South"), "LA": ("Louisiana", "South"),
    "ME": ("Maine", "Northeast"), "MD": ("Maryland", "South"),
    "MA": ("Massachusetts", "Northeast"), "MI": ("Michigan", "Midwest"),
    "MN": ("Minnesota", "Midwest"), "MS": ("Mississippi", "South"),
    "MO": ("Missouri", "Midwest"), "MT": ("Montana", "West"), "NE": ("Nebraska", "Midwest"),
    "NV": ("Nevada", "West"), "NH": ("New Hampshire", "Northeast"),
    "NJ": ("New Jersey", "Northeast"), "NM": ("New Mexico", "West"),
    "NY": ("New York", "Northeast"), "NC": ("North Carolina", "South"),
    "ND": ("North Dakota", "Midwest"), "OH": ("Ohio", "Midwest"),
    "OK": ("Oklahoma", "South"), "OR": ("Oregon", "West"),
    "PA": ("Pennsylvania", "Northeast"), "RI": ("Rhode Island", "Northeast"),
    "SC": ("South Carolina", "South"), "SD": ("South Dakota", "Midwest"),
    "TN": ("Tennessee", "South"), "TX": ("Texas", "South"), "UT": ("Utah", "West"),
    "VT": ("Vermont", "Northeast"), "VA": ("Virginia", "South"),
    "WA": ("Washington", "West"), "WV": ("West Virginia", "South"),
    "WI": ("Wisconsin", "Midwest"), "WY": ("Wyoming", "West"),
}

def to_float(text):
    try:
        return float(text)
    except (TypeError, ValueError):
        return None


def to_int(text):
    number = to_float(text)
    if number is None:
        return None
    return int(number)


def clean_row(raw):
    """Turn one raw CSV row (dict) into a tuple for the loans table, or None to skip it.
    The Kaggle file has a few footer lines (e.g. 'Total amount funded...') with no amount."""
    loan_amnt = to_float(raw.get("loan_amnt"))
    loan_id = to_int(raw.get("id"))
    if loan_amnt is None or loan_id is None:
        return None

    term = (raw.get("term") or "").strip()          # " 36 months"
    term_months = to_int(term.split(" ")[0]) if term else None

    issue = (raw.get("issue_d") or "").strip()      # "Dec-2015"
    issue_month = None
    issue_year = None
    if "-" in issue:
        mon, year = issue.split("-", 1)
        if mon in MONTHS:
            issue_month = year + "-" + MONTHS[mon]  # "2015-12"
            issue_year = to_int(year)

    int_rate = to_float(str(raw.get("int_rate") or "").replace("%", ""))

    def text(name):
        value = (raw.get(name) or "").strip()
        return value if value != "" else None

    return (
        loan_id, loan_amnt, term_months, int_rate, to_float(raw.get("installment")),
        text("grade"), text("sub_grade"), text("emp_length"), text("home_ownership"),
        to_float(raw.get("annual_inc")), text("verification_status"),
        issue_month, issue_year, text("loan_status"), text("purpose"), text("addr_state"),
        to_float(raw.get("dti")), to_int(raw.get("fico_range_low")),
    )


def create_database(path):
    if os.path.exists(path):
        os.remove(path)
    conn = sqlite3.connect(path)
    conn.execute("""
        CREATE TABLE loans (
            loan_id             INTEGER PRIMARY KEY,
            loan_amnt           REAL,
            term_months         INTEGER,
            int_rate            REAL,
            installment         REAL,
            grade               TEXT,
            sub_grade           TEXT,
            emp_length          TEXT,
            home_ownership      TEXT,
            annual_inc          REAL,
            verification_status TEXT,
            issue_month         TEXT,
            issue_year          INTEGER,
            loan_status         TEXT,
            purpose             TEXT,
            addr_state          TEXT,
            dti                 REAL,
            fico_low            INTEGER
        )""")
    conn.execute("""
        CREATE TABLE states (
            addr_state TEXT PRIMARY KEY,
            state_name TEXT NOT NULL,
            region     TEXT NOT NULL
        )""")
    for code in sorted(STATES):
        conn.execute("INSERT INTO states VALUES (?, ?, ?)", (code, STATES[code][0], STATES[code][1]))
    return conn


def add_indexes(conn):
    for column in ["loan_status", "grade", "purpose", "addr_state", "issue_year", "issue_month"]:
        conn.execute("CREATE INDEX idx_loans_%s ON loans(%s)" % (column, column))


INSERT_SQL = "INSERT INTO loans VALUES (" + ", ".join(["?"] * 18) + ")"


def read_rows(raw_file=RAW_FILE):
    with gzip.open(raw_file, "rt", newline="", encoding="utf-8") as f:
        for raw in csv.DictReader(f):
            row = clean_row(raw)
            if row is not None:
                yield row


def build(full=True, raw_file=RAW_FILE, full_db=FULL_DB, sample_db=SAMPLE_DB,
          sample_size=SAMPLE_SIZE, progress=True):
    if not os.path.exists(raw_file):
        print("Raw file not found:", raw_file)
        print("Download it from Kaggle (see README) and put it in data/raw/.")
        sys.exit(1)

    started = time.time()
    rng = random.Random(SAMPLE_SEED)
    sample = []          # reservoir sample: every loan has an equal chance
    seen = 0

    full_conn = create_database(full_db) if full else None
    batch = []
    for row in read_rows(raw_file):
        seen += 1
        if len(sample) < sample_size:
            sample.append(row)
        else:
            j = rng.randint(0, seen - 1)
            if j < sample_size:
                sample[j] = row
        if full_conn is not None:
            batch.append(row)
            if len(batch) >= 50000:
                full_conn.executemany(INSERT_SQL, batch)
                batch = []
        if progress and seen % 250000 == 0:
            print("  read %d loans (%.0f s)" % (seen, time.time() - started))

    if full_conn is not None:
        if batch:
            full_conn.executemany(INSERT_SQL, batch)
        add_indexes(full_conn)
        full_conn.commit()
        full_conn.close()
        print("Full database: %d loans -> %s" % (seen, full_db))

    sample.sort()
    sample_conn = create_database(sample_db)
    sample_conn.executemany(INSERT_SQL, sample)
    add_indexes(sample_conn)
    sample_conn.commit()
    sample_conn.close()
    print("Sample database: %d loans -> %s" % (len(sample), sample_db))
    print("Done in %.0f seconds." % (time.time() - started))


if __name__ == "__main__":
    build(full=("--sample" not in sys.argv))
