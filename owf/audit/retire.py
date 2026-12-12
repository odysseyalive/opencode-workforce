#!/usr/bin/env python3
"""retire - remove one role the way it was hired: by its ownership record, never blindly.

Wave 4, from the upstream's `retire` procedure. The defect it prevents is a role that is
deleted from the chart but not from disk (so dispatch still routes to it) or deleted from disk
but not from the chart (so `owf org` reports drift forever). It removes both, and it refuses
an agent file this project does not own: I4 is the same rule `hire` follows, and a hand-written
agent is not ours to delete.

The chart is generated, so its row is removed through `chart.write_owned`, which reports a
hand-edited chart as a conflict instead of overwriting it. `--dry-run` prints the plan.

Exit 0 on success, 1 on a conflict or an unowned file, 2 when the role is not in the chart.

Python 3.6 floor (owf/platform.md): no f-strings, no capture_output=, no text=.
"""

import os
import re
import sys

from owf.audit import chart as chart_module

AGENTS = os.path.join(".opencode", "agents")


def read_text(path):
    with open(path, "r") as handle:
        return handle.read()


def remove_role_row(text, role):
    """The chart text with the row whose first cell is `role` removed, or None."""
    lines = text.splitlines(True)
    kept = []
    removed = False
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("|"):
            first = stripped.strip("|").split("|")[0].strip()
            if first == role:
                removed = True
                continue
        kept.append(line)
    return ("".join(kept), removed)


def run(argv):
    root = os.getcwd()
    role = None
    dry = False
    args = list(argv)
    while args:
        arg = args.pop(0)
        if arg == "--root":
            if not args:
                sys.stderr.write("owf retire: --root needs a directory\n")
                return 2
            root = args.pop(0)
        elif arg in ("--dry-run", "--review"):
            dry = True
        elif arg in ("-h", "--help"):
            print("usage: owf retire <role> [--root DIR] [--dry-run]\n\n"
                  "Remove the role's agent file and its chart row, both only while the\n"
                  "ownership record still matches. A hand edit is a conflict, not a delete.\n")
            return 0
        elif arg.startswith("-"):
            sys.stderr.write("owf retire: unknown argument %r\n" % arg)
            return 2
        elif role is None:
            role = arg
        else:
            sys.stderr.write("owf retire: one role at a time\n")
            return 2

    if not role:
        sys.stderr.write("usage: owf retire <role> [--root DIR] [--dry-run]\n")
        return 2
    if not re.match(r"^[a-z0-9][a-z0-9-]*$", role):
        sys.stderr.write("owf retire: %r is not a role slug\n" % role)
        return 2

    roles = chart_module.read_chart_roles(root)
    if roles is None:
        sys.stderr.write("owf retire: no chart under %s; run `owf audit --execute` first\n"
                         % root)
        return 2
    if role not in roles:
        sys.stderr.write("owf retire: %s is not in the chart (%s)\n"
                         % (role, ", ".join(roles) or "no roles"))
        return 2

    chart_rel = chart_module.CHART
    chart_path = os.path.join(root, chart_rel)
    record = chart_module.load_record(root)
    agent_rel = os.path.join(AGENTS, role + ".md")
    agent_path = os.path.join(root, agent_rel)
    entry = record.get("generated", {}).get(agent_rel)

    if os.path.exists(agent_path):
        if not entry:
            sys.stderr.write("owf retire: %s is not owned by this project; refusing to delete "
                             "it (I4)\n" % agent_rel)
            return 1
        current = chart_module.sha_file(agent_path)
        if current != entry.get("sha256"):
            sys.stderr.write("owf retire: %s was edited since the hire wrote it; refusing to "
                             "delete it\n" % agent_rel)
            return 1

    try:
        text = read_text(chart_path)
    except IOError as exc:
        sys.stderr.write("owf retire: cannot read the chart (%s)\n" % exc)
        return 1
    new_text, removed = remove_role_row(text, role)
    if not removed:
        sys.stderr.write("owf retire: the chart lists %s but no row matched it\n" % role)
        return 1

    if dry:
        print("would write  %s (row %s removed)" % (chart_rel, role))
        if os.path.exists(agent_path):
            print("would delete %s" % agent_rel)
        print("dry run      nothing was written")
        return 0

    outcome = chart_module.write_owned(root, chart_rel, new_text, record)
    if outcome == "conflict":
        sys.stderr.write("owf retire: the chart was edited by hand; refusing to rewrite it\n")
        return 1
    if outcome == "refused":
        sys.stderr.write("owf retire: the chart is outside .opencode/\n")
        return 1
    if os.path.exists(agent_path):
        os.remove(agent_path)
    record.get("generated", {}).pop(agent_rel, None)
    chart_module.save_record(root, record)
    print("retired      %s" % role)
    print("chart        %s (row removed)" % chart_rel)
    print("agent        %s" % ("removed" if not os.path.exists(agent_path)
                               else "not present"))
    return 0
