#!/usr/bin/env python3
"""cli - `owf audit [--root DIR] [--review|--execute]`.

Review is the default and writes nothing: it prints the chart the project's
evidence supports. Execute writes `.opencode/workforce/org-config.md` once, from
the shipped template, and regenerates `org-chart.md` under the ownership record.

A `org-setup: declined` marker in the project config silences the audit in both
modes, which is what the template promises. A project with no evidence gets no
chart and no config; it gets the charter-first note instead of three invented
roles.
"""

import os
import sys

from owf.audit import chart as chart_module
from owf.audit import design as design_module
from owf.audit import org_chart as org_chart_module
from owf.audit import survey as survey_module

TEMPLATE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                        "data", "org-config.md")


def print_usage(stream):
    stream.write(
        "usage: owf audit [--root DIR] [--review|--execute]\n\n"
        "  --review   (default) print the chart this project's evidence supports\n"
        "  --execute  write .opencode/workforce/org-config.md and org-chart.md\n\n"
        "Never writes .claude/, CLAUDE.md, or AGENTS.md.\n")
    stream.flush()


def run(argv):
    root = os.getcwd()
    execute = False
    args = list(argv)
    while args:
        arg = args.pop(0)
        if arg in ("--review", "--dry-run"):
            execute = False
        elif arg == "--execute":
            execute = True
        elif arg == "--root":
            if not args:
                sys.stderr.write("owf audit: --root needs a directory\n")
                return 2
            root = args.pop(0)
        elif arg in ("-h", "--help"):
            print_usage(sys.stdout)
            return 0
        else:
            sys.stderr.write("owf audit: unknown argument %r\n" % arg)
            return 2

    if not os.path.isdir(root):
        sys.stderr.write("owf audit: no such directory: %s\n" % root)
        return 2

    report = design_module.design(survey_module.survey(root))
    config = chart_module.read_config(root)
    if config and config["setup"] == "declined":
        print("org-setup: declined")
        print("owf audit is silenced for %s; change the marker to run it." % root)
        return 0

    text = chart_module.render_chart(report)
    # The audit's chart carries its detail block: the header stamp and each role's
    # release line, read from the probe records on disk. Without this the release half
    # was a second command (`owf chart --execute`) that an audit-written chart never ran.
    detail_problems = []
    text, detail = org_chart_module.audit_text(root, text, detail_problems)
    drift = chart_module.drift(config, report) if config else []

    if not execute:
        print(text)
        print("")
        if drift:
            for line in drift:
                print("drift: " + line)
        print("review: nothing written (run `owf audit --execute` to write the chart)")
        return 0

    if not report["roles"]:
        sys.stderr.write("owf audit: no roles were proposed, so there is no org to "
                         "write. %s\n" % " ".join(report["notes"]))
        return 1

    written = []
    if config is None:
        try:
            with open(TEMPLATE, "r") as handle:
                template = handle.read()
        except IOError as exc:
            sys.stderr.write("owf audit: cannot read the shipped template (%s)\n" % exc)
            return 2
        content = chart_module.render_config(template, report)
        path = os.path.join(root, chart_module.CONFIG)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as handle:
            handle.write(content)
        written.append(chart_module.CONFIG)
    else:
        drift.insert(0, "org-config.md already exists and was not rewritten")

    record = chart_module.load_record(root)
    outcome = chart_module.write_owned(root, chart_module.CHART, text, record)
    if outcome == "written":
        chart_module.save_record(root, record)
        written.append(chart_module.CHART)
    elif outcome == "same":
        pass
    elif outcome == "conflict":
        sys.stderr.write("owf audit: %s was edited since the audit wrote it; "
                         "nothing was overwritten\n" % chart_module.CHART)
    elif outcome == "refused":
        sys.stderr.write("owf audit: refused to write outside %s\n"
                         % chart_module.WORKFORCE)

    print("audit   %s" % os.path.abspath(root))
    print("roles   %d (plan range %d to %d)"
          % (report["range"]["proposed"], report["range"]["min"],
             report["range"]["max"]))
    for rel in written:
        print("wrote   %s" % rel)
    if outcome == "same":
        print("same    %s (already current)" % chart_module.CHART)
    for line in drift:
        print("drift   %s" % line)
    if outcome in ("conflict", "refused"):
        return 1
    return 0
