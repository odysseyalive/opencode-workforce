#!/usr/bin/env python3
"""cli — `owf bridge [--root DIR] [--review|--execute]`.

Review is the default. Execute writes, and the record it keeps is what makes a second run safe:
a generated file whose bytes no longer match the record is a conflict, not something to overwrite.
"""

import os
import sys

from owf.bridge import census as census_module
from owf.bridge import convert
from owf.bridge import report as report_module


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
                sys.stderr.write("owf bridge: --root needs a directory\n")
                return 2
            root = args.pop(0)
        elif arg in ("-h", "--help"):
            print_usage(sys.stdout)
            return 0
        else:
            sys.stderr.write("owf bridge: unknown argument %r\n" % arg)
            return 2

    if not os.path.isdir(root):
        sys.stderr.write("owf bridge: no such directory: %s\n" % root)
        return 2

    data = census_module.census(root)
    record = convert.load_record(root)
    warnings = []
    results = {"agents": [], "commands": [], "skills": [], "policy": ""}

    if not os.path.isdir(os.path.join(root, ".opencode")):
        warnings.append("no .opencode/ in this tree yet; execute will create it")

    dry = not execute
    convert.convert_agents(root, data, record, warnings, results, dry)
    convert.convert_commands(root, data, record, warnings, results, dry)
    convert.convert_skills(root, data, record, warnings, results, dry)
    convert.convert_policy(root, data, record, warnings, results, dry)

    if execute:
        convert.save_record(root, record)

    text = report_module.render(data, results, warnings, "execute" if execute else "review")
    print(text)

    if execute:
        path = os.path.join(root, ".opencode", "workforce", "bridge-report.md")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as handle:
            handle.write(text)
        print("\nreport written: %s" % path)

    conflicts = sum(1 for group in ("agents", "commands", "skills")
                    for _, _, outcome in results[group] if outcome == "conflict")
    if results.get("policy", "").endswith("conflict"):
        conflicts += 1
    if conflicts:
        sys.stderr.write("owf bridge: %d conflict(s); nothing was overwritten\n" % conflicts)
        return 1
    return 0




def print_usage(stream):
    stream.write(
        "usage: owf bridge [--root DIR] [--review|--execute]\n"
        "       owf convert [--root DIR] [--review|--execute]   (the same command)\n\n"
        "  --review   (default) report what would be written; write nothing\n"
        "  --execute  write generated files under .opencode/, then record their hashes\n\n"
        "Converts .claude/agents, .claude/commands, .claude/skills and settings.json permissions.\n"
        "Never writes .claude/, CLAUDE.md, or AGENTS.md.\n"
    )
