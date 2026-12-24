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
  * a row that names a tracker item instead of a path is counted apart, not called missing;
  * an upstream file added or changed since the `UPSTREAM-REVIEWED:` commit must have a row, or
    a disposition under `## Reviewed and not carried` that says why it is not here. The rows
    alone could not show this: they name only what was carried, so eight upstream releases
    added files and every row still read as current.

Exit 0 when every checkable row agrees, 1 on a mismatch, a missing carried file, an unreviewed
upstream file or a disposition with no reason, 2 when there is no provenance table under the
root. Without the upstream checkout nothing is compared, and the last line says UNCHECKED, not
OK. `--json` prints the same result as a table of records.

Python 3.6 floor (owf/platform.md): no f-strings, no capture_output=, no text=.
"""

import hashlib
import json
import os
import re
import subprocess
import sys

PROVENANCE = os.path.join("owf", "provenance.md")
DEFAULT_UPSTREAM = os.path.expanduser("~/lab/claude-workforce")
REVIEWED = re.compile(r"^UPSTREAM-REVIEWED:\s*`?([0-9a-f]{7,40})\b", re.M)
DISPOSITIONS = "## Reviewed and not carried"
DECISIONS = ("not carried", "deferred")
# What upstream ships that a port could be missing. Its fixtures, changelog and installers are not.
WATCHED = tuple("workforce/" + name
                for name in ("bin", "agents", "skills", "references", "commands"))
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


def dispositions(text):
    """({source path}, [problem]) from the `## Reviewed and not carried` table.

    A row may name several paths, so one reason covers a family, but every path is written out:
    a wildcard would cover the next file upstream adds to that family, unread.
    """
    covered = set()
    problems = []
    for line in text.partition("\n" + DISPOSITIONS + "\n")[2].partition("\n## ")[0].splitlines():
        if not line.startswith("|"):
            continue
        cells = [cell.strip() for cell in re.split(r"(?<!\\)\|", line)[1:-1]]
        paths = re.findall(r"`([^`]+)`", cells[0]) if cells else []
        if not paths:
            continue
        if len(cells) != 3 or cells[1] not in DECISIONS or not cells[2]:
            problems.append("%s: needs %s and a reason" % (paths[0], " or ".join(DECISIONS)))
            continue
        covered.update(paths)
    return covered, problems


def changed_since(upstream, commit):
    """(paths added or changed between `commit` and HEAD, None), or (None, why not)."""
    try:
        proc = subprocess.Popen(
            ["git", "-C", upstream, "diff", "--name-only", "--no-renames", "--diff-filter=d",
             commit, "HEAD", "--"] + list(WATCHED),
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True)
        out, err = proc.communicate()
    except OSError as exc:
        return None, "git did not run (%s)" % exc
    if proc.returncode != 0:
        return None, (err.strip().splitlines() or ["git diff failed"])[0]
    return [line for line in out.splitlines() if line], None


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
                  "each carried file exists. Names each upstream file added or changed since\n"
                  "the last review that no row or disposition covers. Exit 1 on any of them.\n")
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

    text = read_text(os.path.join(root, PROVENANCE))
    covered, problems = dispositions(text)
    covered.update(row["source"] for row in table)
    base = REVIEWED.search(text)
    unreviewed = []
    uncompared = None
    if not have_upstream:
        uncompared = "no upstream at %s" % upstream
    elif base is None:
        uncompared = "no UPSTREAM-REVIEWED line in %s" % PROVENANCE
    else:
        changed, uncompared = changed_since(upstream, base.group(1))
        unreviewed = [path for path in changed or [] if path not in covered]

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
            "reviewed": base.group(1) if base else None,
            "unreviewed": unreviewed,
            "uncompared": uncompared,
            "disposition_problems": problems,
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
        for path in unreviewed:
            print("  UNREVIEWED %s: changed upstream since %s, with no row and no disposition"
                  % (path, base.group(1)))
        for problem in problems:
            print("  PROBLEM  disposition for %s" % problem)
        if uncompared:
            print("  UNCHECKED new upstream files: %s" % uncompared)
        print("  ticket rows (no carried path): %d" % ticket_rows)

    if mismatched or missing or unreviewed or problems:
        if not as_json:
            print("checksums: FAILED (%d stale, %d missing, %d unreviewed, %d problem(s))"
                  % (len(mismatched), len(missing), len(unreviewed), len(problems)))
        return 1
    if not as_json:
        # A carried source that upstream deleted was not compared either.
        gone = [row for row in table if row["record"]["state"] == "source-absent"
                and row["record"]["carried"]]
        print("checksums: %s" % ("UNCHECKED, not a pass" if uncompared or gone else "OK"))
    return 0
