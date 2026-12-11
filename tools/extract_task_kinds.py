#!/usr/bin/env python3
"""extract_task_kinds — read the Python classifier's table and write it as JSON.

The classifier is the one part of the sense runtime that must agree with the upstream
source line for line. Re-typing seven regular expressions into TypeScript is seven chances
to change a `\\b`, and a changed boundary is a silent classification difference. So the
Python module is loaded and its own compiled patterns are read back; the JSON carries the
pattern text `re` compiled, not a hand copy.

The source is `workforce/bin/wf-task-tag` at the pinned commit. It is executed in a
namespace with `__name__` and `__file__` set, because the file reads both at import time.
Nothing in it runs a hook unless `__name__` is `__main__`.

Usage:
  python3 tools/extract_task_kinds.py [--source PATH] [--out PATH] [--commit SHA]

Exits 2 when the source is absent, so a missing upstream is reported rather than writing
an empty table that matches every prompt.

Python 3.6 floor (owf/platform.md § Header): no f-strings.
"""

import argparse
import hashlib
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
DEFAULT_SOURCE = os.path.normpath(os.path.join(
    ROOT, os.pardir, "claude-workforce", "workforce", "bin", "wf-task-tag"))
DEFAULT_OUT = os.path.join(ROOT, "owf", "data", "task-kinds.json")
DEFAULT_COMMIT = "9f97ce96"


def load_source(path):
    """Execute the module and return its namespace. It defines constants only."""
    with open(path, "r") as handle:
        text = handle.read()
    namespace = {"__name__": "wf_task_tag_source", "__file__": path}
    exec(compile(text, path, "exec"), namespace)
    return namespace


def flag_letters(flags):
    letters = ""
    for bit, letter in ((re.I, "i"), (re.S, "s"), (re.M, "m"), (re.X, "x")):
        if flags & bit:
            letters += letter
    return letters


def build(namespace, source, commit, source_sha):
    kinds = []
    for name, pattern, sense, why in namespace["KINDS"]:
        kinds.append({
            "name": name,
            "pattern": pattern.pattern,
            "flags": flag_letters(pattern.flags),
            "sense": sense,
            "why": why,
        })
    filters = {}
    for key, constant in (("asking", "ASKING"), ("injected", "INJECTED"),
                          ("notification", "NOTIFICATION")):
        compiled = namespace.get(constant)
        if compiled is not None:
            filters[key] = {
                "pattern": compiled.pattern,
                "flags": flag_letters(compiled.flags),
            }
    return {
        "version": 1,
        "source": os.path.relpath(source, os.path.dirname(ROOT)).replace(os.sep, "/"),
        "commit": commit,
        "source_sha256": source_sha,
        "head": namespace.get("HEAD"),
        "head_only": sorted(namespace.get("HEAD_ONLY") or []),
        "jury_only": sorted(namespace.get("JURY_ONLY") or []),
        "kinds": kinds,
        "filters": filters,
        "note": "Patterns are re.pattern text read from the source, not a hand copy. "
                "The JS classifier translates Python's \\A to ^ and nothing else.",
    }


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--source", default=DEFAULT_SOURCE)
    parser.add_argument("--out", default=DEFAULT_OUT)
    parser.add_argument("--commit", default=DEFAULT_COMMIT)
    args = parser.parse_args(argv)

    if not os.path.exists(args.source):
        sys.stderr.write("extract_task_kinds: source not found: %s\n" % args.source)
        return 2
    with open(args.source, "rb") as handle:
        source_sha = hashlib.sha256(handle.read()).hexdigest()

    namespace = load_source(args.source)
    table = build(namespace, args.source, args.commit, source_sha)

    out_dir = os.path.dirname(args.out)
    if out_dir and not os.path.isdir(out_dir):
        os.makedirs(out_dir)
    with open(args.out, "w") as handle:
        json.dump(table, handle, indent=2)
        handle.write("\n")

    names = [kind["name"] for kind in table["kinds"]]
    print("wrote %s: %d kinds (%s)" % (args.out, len(names), ", ".join(names)))
    print("source %s at %s, sha256 %s" % (args.source, args.commit, source_sha[:16]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
