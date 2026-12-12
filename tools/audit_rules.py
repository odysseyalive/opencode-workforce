#!/usr/bin/env python3
"""audit_rules — does every mechanism claim name a place where it can be checked?

The defect this answers, 2026-12-12: the inventory marked `wf-task-tag` CARRIED and the
tracker ticked its items, while most of the file's issue-ledger block had been dropped inside
the ported file. `audit_surfaces.py` counts files, so it could not see it. This reads
`owf/data/mechanisms.tsv`, one row per source mechanism, and refuses:

  * a PORTED row whose port file, symbol or test does not exist;
  * a PORTED row whose test file exists but does not name the mechanism or the symbol;
  * an OPEN row with no source line range (a promise with nowhere to look);
  * a file the inventory calls CARRIED that has no mechanism row at all.

It reports PORTED / PARTIAL / OPEN / NOT-APPLICABLE counts and exits 1 on any refusal.
Python 3.6 floor: no f-strings past 3.6 basics (f-strings are allowed on 3.6, the port's
floor forbids them for consistency; this file keeps the same rule).

Usage: python3 tools/audit_rules.py [--file TSV] [--inventory FILE] [--json]
"""

import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
DEFAULT_TSV = os.path.join(ROOT, "owf", "data", "mechanisms.tsv")
DEFAULT_INVENTORY = os.path.join(ROOT, "plan", "conversion-inventory.md")
STATES = ("PORTED", "PARTIAL", "OPEN", "NOT-APPLICABLE")
COLUMNS = ("mechanism", "source", "lines", "port", "symbol", "test", "state", "note")


def read(path):
    with open(path, "r") as handle:
        return handle.read()


def parse(path):
    rows = []
    problems = []
    for number, line in enumerate(read(path).splitlines(), 1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        parts = line.split("\t")
        if len(parts) < len(COLUMNS):
            parts = parts + [""] * (len(COLUMNS) - len(parts))
        row = dict(zip(COLUMNS, parts))
        if row["mechanism"] == "mechanism" and row["state"] == "state":
            continue
        if row["state"] not in STATES:
            problems.append("line %d: unknown state %r" % (number, row["state"]))
        rows.append(row)
    return rows, problems


def symbol_in(path, symbol):
    if not os.path.isfile(path):
        return False
    text = read(path)
    # A symbol is a function, constant or export; a word-boundary match is enough to prove it
    # is named, and the test binding is what proves the behaviour.
    return re.search(r"(?<![A-Za-z0-9_])" + re.escape(symbol) + r"(?![A-Za-z0-9_])",
                     text) is not None


# A BINDING, NOT A MENTION. `symbol_in` is satisfied by a word in a comment, which is how
# three rows named `census`, `run` and `validate` while the port defines `Census`, `main` and
# `findings`: the audit said OK over a binding that did not exist. A PORTED row must name a
# definition in the file's own language. Measured 2026-12-12 by mutating every PORTED row's
# symbol: the three that survived only to a mention were the ones found here.
BINDING = {
    ".py": r"^\s*(?:def|class)\s+%s\b",
    ".js": r"^\s*(?:export\s+)?(?:async\s+)?(?:function|const|let|var|class)\s+%s\b",
    ".mjs": r"^\s*(?:export\s+)?(?:async\s+)?(?:function|const|let|var|class)\s+%s\b",
}


def defined_in(path, symbol):
    """Whether `symbol` is DEFINED in `path`, by the file's own declaration syntax."""
    if not os.path.isfile(path):
        return False
    pattern = BINDING.get(os.path.splitext(path)[1])
    if pattern is None:
        return symbol_in(path, symbol)
    return re.search(pattern % re.escape(symbol), read(path), re.M) is not None


def check(rows):
    problems = []
    counts = dict((state, 0) for state in STATES)
    for row in rows:
        counts[row["state"]] = counts.get(row["state"], 0) + 1
        name = row["mechanism"]
        if not row["source"] or not row["lines"]:
            problems.append("%s: no source citation" % name)
        if row["state"] == "PORTED":
            if row["port"] in ("", "-"):
                problems.append("%s: PORTED with no port file" % name)
                continue
            port = os.path.join(ROOT, row["port"])
            if not os.path.isfile(port):
                problems.append("%s: port file missing: %s" % (name, row["port"]))
            elif row["symbol"] not in ("", "-") and not defined_in(port, row["symbol"]):
                problems.append("%s: symbol %r is not defined in %s"
                                % (name, row["symbol"], row["port"]))
            if row["test"] in ("", "-"):
                problems.append("%s: PORTED with no test" % name)
            else:
                test = os.path.join(ROOT, row["test"])
                if not os.path.isfile(test):
                    problems.append("%s: test missing: %s" % (name, row["test"]))
                else:
                    body = read(test)
                    token = row["symbol"] if row["symbol"] not in ("", "-") else name
                    if token not in body and name not in body:
                        problems.append("%s: test %s does not name %r"
                                        % (name, row["test"], token))
        elif row["state"] == "PARTIAL":
            if row["port"] not in ("", "-") and not os.path.isfile(
                    os.path.join(ROOT, row["port"])):
                problems.append("%s: PARTIAL names a missing port file: %s"
                                % (name, row["port"]))
    return problems, counts


def carried_without_rows(rows, inventory):
    """Source files the inventory calls CARRIED that have no mechanism row at all.

    The inventory's hook table names files in backticks; a row is carried when the line holds
    CARRIED. Only `workforce/bin/*` is checked, because a reference page has no mechanism to
    enumerate this way.
    """
    sources = set(row["source"] for row in rows)
    missing = []
    for line in inventory.splitlines():
        if "CARRIED" not in line.upper():
            continue
        for match in re.finditer(r"`(wf-[A-Za-z0-9_.-]+)`", line):
            path = "workforce/bin/" + match.group(1)
            if path not in sources and path not in missing:
                missing.append(path)
    return missing


def main(argv):
    tsv = DEFAULT_TSV
    inventory = DEFAULT_INVENTORY
    as_json = False
    while argv:
        arg = argv.pop(0)
        if arg == "--file" and argv:
            tsv = argv.pop(0)
        elif arg == "--inventory" and argv:
            inventory = argv.pop(0)
        elif arg == "--json":
            as_json = True
        elif arg in ("-h", "--help"):
            print("usage: audit_rules [--file TSV] [--inventory FILE] [--json]")
            return 0
        else:
            sys.stderr.write("audit_rules: unknown argument %r\n" % arg)
            return 2

    rows, problems = parse(tsv)
    binding, counts = check(rows)
    problems += binding
    unrowed = carried_without_rows(rows, read(inventory)) if os.path.isfile(inventory) else []
    for path in unrowed:
        problems.append("%s: inventory says CARRIED, no mechanism row" % path)

    report = {
        "rows": len(rows),
        "states": counts,
        "problems": problems,
        "carried_without_mechanism_rows": unrowed,
    }
    if as_json:
        print(json.dumps(report, indent=2, sort_keys=True))
    else:
        print("mechanisms %d: %s" % (len(rows), ", ".join(
            "%s %d" % (state, counts.get(state, 0)) for state in STATES)))
        for problem in problems:
            print("  FAIL %s" % problem)
    if problems:
        if not as_json:
            print("")
            print("audit_rules: FAILED (%d)" % len(problems))
        return 1
    if not as_json:
        print("")
        print("audit_rules: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
