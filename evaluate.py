"""
evaluate.py - runs the final-project evaluation on the real Lending Club data.

Owner: Swathi (runner and metrics)

For every question in eval_questions.py it runs the agent, checks the answer
with verify.py (against the hand-checked answers from expected_lending.py),
and records accuracy, time and tokens.

Before the first run, compute the hand-checked answers once:
    python3 expected_lending.py            # for the full database
    python3 expected_lending.py --sample   # for the 20k sample

Run:
    python3 evaluate.py                          # all questions, full data, think off, guard on
    python3 evaluate.py --think on               # experiment 1: thinking mode on
    python3 evaluate.py --guard off              # experiment 2: value guard off
    python3 evaluate.py --strict on              # experiment 3: look-before-filter + no repeated failures
    python3 evaluate.py --rescore runs/eval_X    # re-check a saved run with the current verifier
    python3 evaluate.py --ids F1,U1              # some questions
    python3 evaluate.py --types unclear,filter   # some question types
    python3 evaluate.py --sample                 # the 20k sample (what ships in the repo)
    python3 evaluate.py --repeats 2
    python3 evaluate.py --compare runs/eval_A runs/eval_B   # side-by-side summary

Output: runs/eval_<date>_<time>_<data>_think-<on|off>_guard-<on|off>/
    SUMMARY.md     accuracy by question type, time, tokens, every failure
    RUN_RECORD.md  every decision, tool call, result and check (same format as demo.py)
    results.csv    one row per run, for the report's tables
    trace.jsonl    the complete raw trace
"""

import argparse
import csv
import datetime
import json
import os
import sys

import agent
import db_tools
import demo
import eval_questions
import expected_lending
import verify

HERE = os.path.dirname(os.path.abspath(__file__))

# Numbers an answer may mention without them being "claims": years in the data
# range and the two loan terms (e.g. "issued in 2016", "60-month loans").
IGNORED_ANSWER_NUMBERS = [float(y) for y in range(2007, 2020)] + [36.0, 60.0]


def tolerance(measure):
    """How close a reported number must be to the hand-checked one."""
    if measure == "count":
        return {"abs_tol": 0.5, "allow_scale": False}        # counts must be exact
    kind = measure[0]
    if kind == "sum":
        return {"rel_tol": 0.0005, "allow_scale": False}     # totals within 0.05%
    return {"abs_tol": 0.051, "allow_scale": False}          # averages/rates: 2 dp, 1 dp ok


def names_for(question, group):
    group = str(group)       # a group can be a number, e.g. the year 2018 in D6
    names = list((question.get("names") or {}).get(group, [group]))
    if "_" in group:
        names.append(group.replace("_", " "))                # debt_consolidation -> debt consolidation
    return names


def build_case(question, expected):
    case = {
        "id": question["id"], "kind": question["kind"], "type": question["type"],
        "title": "%s (%s)" % (question["id"], question["type"]),
        "question": question["question"], "why_chosen": question["why"],
        "accepted_statuses": question["accepted_statuses"],
        "expected_numbers": [], "must_mention_any": [],
        "simulate_db_failure": question.get("simulate_db_failure", False),
        "ignore_answer_numbers": IGNORED_ANSWER_NUMBERS,
        "status_column": "loan_status",
        "hand_checked": {},
    }
    if question.get("require_assumption"):
        case["assumption_must_mention"] = ""                 # any stated assumption
    if "options" in question:
        case["expected_options"] = []
        for option in question["options"]:
            r = expected[question["id"] + "/" + option["label"]]
            entry = {"label": option["label"], "numbers": [r["value"]]}
            if "group" in r:
                entry["must_mention_any"] = names_for(question, r["group"])
                case["hand_checked"][option["label"]] = "%s = %s" % (r["group"], r["value"])
            else:
                case["hand_checked"][option["label"]] = r["value"]
            case["expected_options"].append(entry)
        case.update(tolerance(question["options"][0]["measure"]))
    elif "measure" in question:
        r = expected[question["id"]]
        case["expected_numbers"] = [r["value"]]
        if "group" in r:
            case["must_mention_any"] = names_for(question, r["group"])
            case["hand_checked"] = {"group": r["group"], "value": r["value"], "tie": r["tie"]}
        else:
            case["hand_checked"] = {"value": r["value"], "loans": r["loans"]}
        case.update(tolerance(question["measure"]))
    return case


def interpretation(verification):
    for note in verification["notes"]:
        if note.startswith("Interpretation the agent chose: "):
            return note[len("Interpretation the agent chose: "):].rstrip(".")
    return ""


def trace_stats(outcome):
    stats = {"tool_calls": 0, "sql_errors": 0, "guard_refusals": 0, "schema_calls": 0, "value_checks": 0}
    for step in outcome["steps"]:
        if step.get("type") not in ("tool_call", "final_answer"):
            continue
        stats["tool_calls"] += 1
        tool = step.get("tool")
        result = step.get("result") or {}
        if tool == "get_schema":
            stats["schema_calls"] += 1
        if tool == "get_distinct_values":
            stats["value_checks"] += 1
        if tool == "run_sql" and not result.get("ok", True):
            if "Query refused" in result.get("error", ""):
                stats["guard_refusals"] += 1
            elif "simulated outage" not in result.get("error", ""):
                stats["sql_errors"] += 1
    return stats


def failed_checks(verification):
    names = []
    for check in verification["checks"]:
        if not check["passed"]:
            names.append(check["check"])
    return names


def write_summary(path, info, rows):
    types = []
    for row in rows:
        if row["type"] not in types:
            types.append(row["type"])
    lines = ["# Evaluation summary", "",
             "- **Date:** %s" % info["date"], "- **Model:** %s" % info["model"],
             "- **Data:** %s (%s loans)" % (info["db_path"], info["loans"]),
             "- **Thinking:** %s | **Value guard:** %s | **Strict mode:** %s | **Repeats:** %d"
             % (info["think"], info["guard"], info.get("strict", "off"), info["repeats"]), "",
             "| Question type | Runs | Passed | Accuracy | Avg time (s) | Avg tokens in/out | Avg tool calls |",
             "|---|---|---|---|---|---|---|"]

    def block(label, subset):
        n = len(subset)
        passed = sum(1 for r in subset if r["passed"])
        avg = lambda key: sum(float(r[key]) for r in subset) / n if n else 0
        return "| %s | %d | %d | %.0f%% | %.1f | %.0f / %.0f | %.1f |" % (
            label, n, passed, 100.0 * passed / n if n else 0, avg("wall_seconds"),
            avg("prompt_tokens"), avg("output_tokens"), avg("tool_calls"))

    for t in types:
        lines.append(block(t, [r for r in rows if r["type"] == t]))
    lines.append(block("**All**", rows))
    lines += ["", "## Every run", "",
              "| Question | Type | Run | Result | Final status | Interpretation | Guard refusals | SQL errors | Failed checks |",
              "|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        lines.append("| %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
            r["id"], r["type"], r["repeat"], "PASS" if r["passed"] else "**FAIL**", r["final_status"],
            r["interpretation"] or "", r["guard_refusals"], r["sql_errors"], r["failed_checks"] or ""))
    lines += ["", "Full traces: `RUN_RECORD.md`. Raw data: `results.csv`, `trace.jsonl`."]
    with open(path, "w") as f:
        f.write("\n".join(lines) + "\n")


def results_file(run_dir):
    """A re-scored run is compared by its re-scored results."""
    rescored = os.path.join(run_dir, "results_rescored.csv")
    return rescored if os.path.exists(rescored) else os.path.join(run_dir, "results.csv")


def compare(dir_a, dir_b):
    def load(d):
        print("  using", os.path.relpath(results_file(d)))
        with open(results_file(d)) as f:
            return list(csv.DictReader(f))
    a, b = load(dir_a), load(dir_b)
    print("A:", dir_a)
    print("B:", dir_b)
    types = []
    for r in a + b:
        if r["type"] not in types:
            types.append(r["type"])
    print("\n%-10s %12s %12s %14s %14s" % ("type", "A accuracy", "B accuracy", "A avg sec", "B avg sec"))

    def acc(rows):
        return "%d/%d" % (sum(r["passed"] == "True" for r in rows), len(rows)) if rows else "-"

    def sec(rows):
        return "%.1f" % (sum(float(r["wall_seconds"]) for r in rows) / len(rows)) if rows else "-"
    for t in types + ["ALL"]:
        ra = [r for r in a if t in ("ALL", r["type"])]
        rb = [r for r in b if t in ("ALL", r["type"])]
        print("%-10s %12s %12s %14s %14s" % (t, acc(ra), acc(rb), sec(ra), sec(rb)))
    result_a = {(r["id"], r["repeat"]): r["passed"] for r in a}
    print("\nQuestions whose result changed:")
    changed = 0
    for r in b:
        key = (r["id"], r["repeat"])
        if key in result_a and result_a[key] != r["passed"]:
            changed += 1
            print("  %s run %s: A=%s  B=%s" % (r["id"], r["repeat"],
                                              "PASS" if result_a[key] == "True" else "FAIL",
                                              "PASS" if r["passed"] == "True" else "FAIL"))
    if not changed:
        print("  none")


def rescore(run_dir):
    """Re-check a saved run with the current verifier, without re-running the model.
    Used when a checker bug is found, so earlier runs are scored by the same rules.
    The original files are kept; new ones get the suffix _rescored."""
    data_name = "sample" if "_sample_" in os.path.basename(run_dir) else "full"
    db_path = db_tools.DATASETS["lending"]["sample_path" if data_name == "sample" else "path"]
    db_tools.use_dataset("lending", db_path)
    with open(expected_lending.expected_path(data_name)) as f:
        expected = json.load(f)
    by_id = {q["id"]: q for q in eval_questions.QUESTIONS}
    with open(os.path.join(run_dir, "results.csv")) as f:
        old_rows = {(r["id"], r["repeat"]): r for r in csv.DictReader(f)}
    rows, changed = [], []
    with open(os.path.join(run_dir, "trace.jsonl")) as f:
        for line in f:
            saved = json.loads(line)
            question = by_id[saved["id"]]
            case = build_case(question, expected)
            # keep the original database-unchanged result (hashes were taken during the run)
            unchanged = all(c["passed"] for c in saved["verification"]["checks"]
                            if c["check"] == "Database unchanged")
            verification = verify.verify_case(case, saved["outcome"], "same", "same" if unchanged else "differ")
            old = old_rows[(saved["id"], str(saved["repeat"]))]
            row = dict(old)
            row["passed"] = verification["passed"]
            row["interpretation"] = interpretation(verification)
            row["failed_checks"] = "; ".join(failed_checks(verification))
            rows.append(row)
            if str(verification["passed"]) != old["passed"]:
                changed.append("%s run %s: %s -> %s (%s)" % (
                    saved["id"], saved["repeat"], "PASS" if old["passed"] == "True" else "FAIL",
                    "PASS" if verification["passed"] else "FAIL", old["failed_checks"] or "-"))
    with open(os.path.join(run_dir, "results_rescored.csv"), "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    info = {"date": datetime.datetime.now().strftime("%Y-%m-%d %H:%M") + " (re-scored)",
            "model": "see the original SUMMARY.md", "db_path": os.path.relpath(db_path, HERE),
            "loans": expected["_loans"], "think": rows[0]["think"], "guard": rows[0]["guard"],
            "strict": rows[0].get("strict", "off"), "repeats": max(int(r["repeat"]) for r in rows)}
    write_summary(os.path.join(run_dir, "SUMMARY_rescored.md"), info, rows)
    passed = sum(1 for r in rows if r["passed"])
    print("Re-scored %s: %d of %d passed." % (run_dir, passed, len(rows)))
    print("Changed results:" if changed else "No results changed.")
    for line in changed:
        print("  " + line)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--sample", action="store_true", help="use the 20k sample database")
    parser.add_argument("--think", choices=["on", "off"], default="off")
    parser.add_argument("--guard", choices=["on", "off"], default="on")
    parser.add_argument("--strict", choices=["on", "off"], default="off")
    parser.add_argument("--rescore", metavar="RUN_DIR")
    parser.add_argument("--ids", help="comma-separated question ids")
    parser.add_argument("--types", help="comma-separated question types")
    parser.add_argument("--repeats", type=int, default=1)
    parser.add_argument("--compare", nargs=2, metavar=("RUN_A", "RUN_B"))
    parser.add_argument("--model-call", help=argparse.SUPPRESS)   # tests only
    args = parser.parse_args()

    if args.compare:
        compare(args.compare[0], args.compare[1])
        return
    if args.rescore:
        rescore(args.rescore)
        return

    data_name = "sample" if args.sample else "full"
    db_path = db_tools.DATASETS["lending"]["sample_path" if args.sample else "path"]
    if not os.path.exists(db_path):
        print("Database not found:", db_path)
        print("Build it with: python3 build_lending_db.py" + (" --sample" if args.sample else ""))
        sys.exit(1)
    expected_file = expected_lending.expected_path(data_name)
    if not os.path.exists(expected_file):
        print("Hand-checked answers not found:", expected_file)
        print("Compute them with: python3 expected_lending.py" + (" --sample" if args.sample else ""))
        sys.exit(1)
    with open(expected_file) as f:
        expected = json.load(f)

    db_tools.use_dataset("lending", db_path)
    think = args.think == "on"
    guard = args.guard == "on"
    strict = args.strict == "on"

    questions = eval_questions.QUESTIONS
    if args.ids:
        wanted = args.ids.split(",")
        questions = [q for q in questions if q["id"] in wanted]
    if args.types:
        wanted = args.types.split(",")
        questions = [q for q in questions if q["type"] in wanted]
    if not questions:
        print("No questions selected.")
        return

    if args.model_call == "fake":
        from tests import fake_lending_model
        model_name = "SCRIPTED FAKE MODEL (plumbing test only)"
        make_call = fake_lending_model.make_fake_model
    else:
        import model_client
        model_name = model_client.model_description(think)

        def make_call(question_id):
            return lambda messages, tool_specs: model_client.call_ollama(messages, tool_specs, think=think)

    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    run_dir = os.path.join(HERE, "runs", "eval_%s_%s_think-%s_guard-%s%s%s" % (
        stamp, data_name, args.think, args.guard, "_strict" if strict else "",
        "_FAKE" if args.model_call == "fake" else ""))
    os.makedirs(run_dir, exist_ok=True)
    print("Model:", model_name)
    print("Data:", db_path, "(%s loans)" % expected["_loans"])
    print("Thinking: %s | Value guard: %s | Strict: %s" % (args.think, args.guard, args.strict))
    print("Writing results to", run_dir)

    runs, rows = [], []
    for question in questions:
        case = build_case(question, expected)
        for repeat in range(1, args.repeats + 1):
            print("")
            print("=" * 78)
            print("%s [%s] (run %d): %s" % (question["id"], question["type"], repeat, question["question"]))
            print("-" * 78)
            context = {"simulate_db_failure": case["simulate_db_failure"], "value_guard": guard,
                       "strict": strict}
            hash_before = verify.file_hash(db_path)
            outcome = agent.run_agent(question["question"], make_call(question["id"]), context)
            hash_after = verify.file_hash(db_path)
            verification = verify.verify_case(case, outcome, hash_before, hash_after)
            for check in verification["checks"]:
                print("  %s %s: %s" % ("PASS" if check["passed"] else "FAIL", check["check"], check["detail"][:200]))
            for note in verification["notes"]:
                print("  NOTE", note)
            print("  RESULT:", "PASS" if verification["passed"] else "FAIL")

            stats = trace_stats(outcome)
            final = outcome["final"]
            row = {"id": question["id"], "type": question["type"], "kind": question["kind"],
                   "repeat": repeat, "passed": verification["passed"],
                   "final_status": final["status"] if final else "(none: %s)" % outcome["stop_reason"],
                   "interpretation": interpretation(verification),
                   "failed_checks": "; ".join(failed_checks(verification)),
                   "prompt_tokens": outcome["usage"]["prompt_tokens"],
                   "output_tokens": outcome["usage"]["output_tokens"],
                   "wall_seconds": outcome["usage"]["wall_seconds"],
                   "think": args.think, "guard": args.guard, "strict": args.strict, "data": data_name}
            row.update(stats)
            rows.append(row)
            runs.append({"case": case, "repeat": repeat, "outcome": outcome, "verification": verification})

    info = {"date": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"), "model": model_name,
            "db_path": os.path.relpath(db_path, HERE), "loans": expected["_loans"],
            "database": "Lending Club (public, CC0), %s loans, %s" % (expected["_loans"], os.path.relpath(db_path, HERE)),
            "think": args.think, "guard": args.guard, "strict": args.strict, "repeats": args.repeats,
            "fake": args.model_call == "fake"}
    with open(os.path.join(run_dir, "results.csv"), "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    with open(os.path.join(run_dir, "trace.jsonl"), "w") as f:
        for run in runs:
            f.write(json.dumps({"id": run["case"]["id"], "repeat": run["repeat"],
                                "question": run["case"]["question"], "outcome": run["outcome"],
                                "verification": run["verification"]}, default=str) + "\n")
    write_summary(os.path.join(run_dir, "SUMMARY.md"), info, rows)
    demo.write_record(os.path.join(run_dir, "RUN_RECORD.md"), info, runs)

    passed = sum(1 for r in rows if r["passed"])
    print("")
    print("=" * 78)
    print("Passed %d of %d runs. Summary: %s" % (passed, len(rows), os.path.join(run_dir, "SUMMARY.md")))


if __name__ == "__main__":
    main()
