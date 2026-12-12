#!/usr/bin/env python3
"""checksums - does each imported file still match the source it claims?

Wave 4, from the upstream's `checksums` procedure (inventory §4: "`checksums` becomes the
provenance check"). `owf/provenance.md` records, per imported file, the source path, the pinned
commit, the source's sha256 prefix, and where the text was carried. The defect it prevents is a
provenance row that describes a file nobody re-read: a pin drifts, a source changes under a
recorded hash, or the carried copy is deleted, and the table keeps claiming all three.

This command re-reads the table and re-hashes:

  * the carried path must exist for every row that names one;
  * when the upstream checkout is present, the source bytes must hash to the recorded prefix;
  * a row that names a tracker item instead of a path is counted apart, not called missing.

Exit 0 when every checkable row agrees, 1 on a mismatch or a missing carried file, 2 when there
is no provenance table under the root. `--json` prints the same result as a table of records.

Python 3.6 floor (owf/platform.md): no f-strings, no capture_output=, no text=.
"""

import hashlib
import json
import os
import re
import sys

PROVENANCE = os.path.join("owf", "provenance.md")
DEFAULT_UPSTREAM = os.path.expanduser("~/lab/claude-workforce")
TICKET = re.compile(r"\b(?:Stage|tracker|item|wave)\b", re.I)


def read_text(path):
    with open(path, "r") as handle:
        return handle.read()


def strip_ticks(value):
    return value.strip().strip("`").strip()


def rows(root):
    """(source, commit, sha_prefix, carried, defect) for each table row, or None."""
    path = os.path.join(root, PROVENANCE)
    if not os.path.isfile(path):
        return None
    found = []
    for line in read_text(path).splitlines():
        line = line.strip()
        if not line.startswith("|"):
            continue
        cells = [cell.strip() for cell in re.split(r"(?<!\\)\|", line)[1:-1]]
        if len(cells) != 5:
            continue
        source = strip_ticks(cells[0])
        if not source or source.lower() == "source" or set(source) <= set("-: "):
            continue
        found.append({
            "source": source,
            "commit": strip_ticks(cells[1]),
            "sha_prefix": strip_ticks(cells[2]).split("\u2026")[0].split("...")[0].strip(),
            "carried": cells[3],
            "defect": cells[4],
        })
    return found


def carried_path(cell):
    """The first backticked path in a `carried as` cell, or None for a tracker item."""
    match = re.search(r"`([^`]+)`", cell or "")
    if not match:
        return None
    value = match.group(1).strip()
    if "/" not in value or TICKET.search(cell.replace(value, "")):
        return None
    return value


def digest(path):
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


def run(argv):
    root = os.getcwd()
    upstream = DEFAULT_UPSTREAM
    as_json = False
    args = list(argv)
    while args:
        arg = args.pop(0)
        if arg == "--root":
            if not args:
                sys.stderr.write("owf checksums: --root needs a directory\n")
                return 2
            root = args.pop(0)
        elif arg == "--upstream":
            if not args:
                sys.stderr.write("owf checksums: --upstream needs a directory\n")
                return 2
            upstream = args.pop(0)
        elif arg == "--json":
            as_json = True
        elif arg in ("-h", "--help"):
            print("usage: owf checksums [--root DIR] [--upstream DIR] [--json]\n\n"
                  "Re-hashes every provenance row against the pinned source and checks that\n"
                  "each carried file exists. Exit 1 on a mismatch or a missing file.\n")
            return 0
        else:
            sys.stderr.write("owf checksums: unknown argument %r\n" % arg)
            return 2

    table = rows(root)
    if table is None:
        sys.stderr.write("owf checksums: no %s under %s\n" % (PROVENANCE, root))
        return 2

    have_upstream = os.path.isdir(upstream)
    checked = []
    mismatched = []
    missing = []
    unchecked = []
    ticket_rows = 0
    for row in table:
        carried = carried_path(row["carried"])
        state = "ok"
        if carried is None:
            ticket_rows += 1
        elif not os.path.exists(os.path.join(root, carried)):
            missing.append(carried)
            state = "missing-carried"
        if have_upstream and row["sha_prefix"]:
            source = os.path.join(upstream, row["source"])
            if not os.path.isfile(source):
                if state == "ok":
                    state = "source-absent"
                unchecked.append(row["source"])
            else:
                actual = digest(source)
                if not actual.startswith(row["sha_prefix"]):
                    if state == "ok":
                        state = "stale"
                    mismatched.append({"source": row["source"],
                                       "recorded": row["sha_prefix"],
                                       "actual": actual[:len(row["sha_prefix"])]})
                elif carried is not None and state == "ok":
                    checked.append(row["source"])
        elif not have_upstream:
            unchecked.append(row["source"])
        row["record"] = {
            "source": row["source"],
            "commit": row["commit"],
            "sha_prefix": row["sha_prefix"],
            "carried": carried,
            "state": state,
        }

    if as_json:
        print(json.dumps({
            "root": os.path.abspath(root),
            "upstream": os.path.abspath(upstream) if have_upstream else None,
            "rows": len(table),
            "checked": len(checked),
            "mismatched": mismatched,
            "missing_carried": missing,
            "unchecked": unchecked,
            "ticket_rows": ticket_rows,
            "records": [row["record"] for row in table],
        }, indent=2, sort_keys=True))
    else:
        print("checksums: %d provenance row(s), %d checked against the source"
              % (len(table), len(checked)))
        if not have_upstream:
            print("  no upstream at %s; hashes unchecked (pass --upstream DIR)" % upstream)
        for item in mismatched:
            print("  STALE    %s: recorded %s, now %s"
                  % (item["source"], item["recorded"], item["actual"]))
        for path in missing:
            print("  MISSING  carried file %s" % path)
        for source in unchecked:
            print("  UNCHECKED %s" % source)
        print("  ticket rows (no carried path): %d" % ticket_rows)

    if mismatched or missing:
        if not as_json:
            print("checksums: FAILED (%d stale, %d missing)"
                  % (len(mismatched), len(missing)))
        return 1
    if not as_json:
        print("checksums: OK")
    return 0
