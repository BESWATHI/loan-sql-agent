"""
tests/make_fake_lending.py - writes a small FAKE file shaped like the Kaggle
Lending Club file, so the final-project code can be tested without the real
374 MB download (for example on a new laptop, or by a grader).

The values are random and mean nothing. Never use it as evidence.

    python3 -m tests.make_fake_lending /path/to/output.csv.gz [rows]
"""

import csv
import gzip
import random
import sys

HEADER = ["id", "member_id", "loan_amnt", "funded_amnt", "funded_amnt_inv", "term",
          "int_rate", "installment", "grade", "sub_grade", "emp_title", "emp_length",
          "home_ownership", "annual_inc", "verification_status", "issue_d",
          "loan_status", "pymnt_plan", "url", "desc", "purpose", "title", "zip_code",
          "addr_state", "dti", "delinq_2yrs", "earliest_cr_line", "fico_range_low",
          "fico_range_high"]

STATUSES = [("Fully Paid", 48), ("Current", 39), ("Charged Off", 12),
            ("Late (31-120 days)", 1), ("In Grace Period", 0.4), ("Late (16-30 days)", 0.2),
            ("Does not meet the credit policy. Status:Fully Paid", 0.1),
            ("Does not meet the credit policy. Status:Charged Off", 0.05), ("Default", 0.01)]
PURPOSES = [("debt_consolidation", 56), ("credit_card", 23), ("home_improvement", 7),
            ("other", 6), ("major_purchase", 2), ("medical", 1), ("small_business", 1),
            ("car", 1), ("vacation", 0.7), ("moving", 0.7), ("house", 0.6),
            ("wedding", 0.1), ("renewable_energy", 0.06), ("educational", 0.02)]
STATES = ["CA", "TX", "NY", "FL", "IL", "NJ", "PA", "OH", "GA", "VA", "NC", "MI", "MA",
          "AZ", "WA", "MD", "CO", "MN", "MO", "IN", "TN", "NV", "CT", "WI", "OR", "AL",
          "SC", "LA", "KY", "OK", "KS", "AR", "UT", "NM", "MS", "HI", "NH", "RI", "WV",
          "NE", "MT", "DE", "DC", "AK", "WY", "SD", "VT", "ME", "ID", "ND", "IA"]
EMP = ["10+ years", "2 years", "< 1 year", "3 years", "1 year", "5 years", "4 years",
       "6 years", "7 years", "8 years", "9 years", ""]
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def pick(rng, weighted):
    names = [w[0] for w in weighted]
    weights = [w[1] for w in weighted]
    return rng.choices(names, weights=weights)[0]


def main(path, rows=40000, seed=11):
    rng = random.Random(seed)
    with gzip.open(path, "wt", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(HEADER)
        for i in range(rows):
            grade = rng.choices("ABCDEFG", weights=[19, 29, 29, 15, 6, 2, 0.6])[0]
            rate = round(6 + "ABCDEFG".index(grade) * 3.6 + rng.uniform(-1.5, 1.5), 2)
            year = rng.choices(range(2007, 2019), weights=[1, 2, 4, 8, 15, 30, 60, 85, 140, 150, 160, 165])[0]
            amount = rng.choice([1000, 5000, 10000, 12000, 15000, 20000, 24000, 35000, 40000])
            row = [str(68000000 + i), "", str(amount), str(amount), str(amount),
                   rng.choice([" 36 months", " 60 months"]), "%.2f" % rate, "%.2f" % (amount / 30.0),
                   grade, grade + str(rng.randint(1, 5)), "Teacher", rng.choice(EMP),
                   rng.choices(["MORTGAGE", "RENT", "OWN", "ANY", "NONE"], weights=[49, 39, 11, 0.05, 0.01])[0],
                   str(round(rng.lognormvariate(11.1, 0.5), 2)),
                   rng.choice(["Source Verified", "Not Verified", "Verified"]),
                   "%s-%d" % (rng.choice(MONTHS), year), pick(rng, STATUSES), "n", "", "",
                   pick(rng, PURPOSES), "Debt consolidation", "123xx", rng.choice(STATES),
                   rng.choice(["%.2f" % rng.uniform(0, 40)] * 30 + [""]), "0", "Aug-2003",
                   str(rng.choice(range(660, 850, 5))), "0"]
            writer.writerow(row)
        # The real file ends with summary lines that are not loans.
        writer.writerow(["Total amount funded in policy code 1: 1465324575"] + [""] * (len(HEADER) - 1))
        writer.writerow(["Total amount funded in policy code 2: 521953170"] + [""] * (len(HEADER) - 1))


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 40000)
