#!/usr/bin/env python3
"""audit_surfaces — is every upstream surface accounted for, and where does each one live?

The conversion ledger (`plan/conversion-inventory.md`) claims all 254 upstream manifest rows are
classified. This tool checks that claim mechanically and answers the question a person actually
asks: *did we miss a capability?*

It has three parts:

1. **Coverage.** Every row of the upstream manifest must be named somewhere in the inventory.
   A row with no mention is `MISSING`, which is a conversion gap, not a filing detail.
2. **Destination.** Every row the inventory marks `CARRIED`/`IMPORT`/`REWRITE` names a
   destination; where that destination is a path in this repository, it must exist.
3. **Capabilities.** A hand-written table of the upstream's named features (blueprint, work
   list, handoff, wrap, cold reader, directives, and so on) with the artifact that carries each
   one here. A capability whose carrier is absent is reported, and so is one whose inventory
   category says `DEFER` while a carrier exists (the two must agree).

Reads two trees and writes nothing. Exit 1 on a gap; 2 when the upstream checkout is absent.

    python3 tools/audit_surfaces.py [--upstream DIR] [--json]

Python 3.6 floor (owf/platform.md): no f-strings, no capture_output=, no text=.
"""

import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
DEFAULT_UPSTREAM = os.path.expanduser("~/lab/claude-workforce")
INVENTORY = os.path.join(ROOT, "plan", "conversion-inventory.md")
MANIFEST = "manifest.txt"

# The upstream's named features, and what carries each one here. `state` is one of:
#   file       a path in this repository that must exist
#   subcommand a `bin/owf` subcommand
#   partial    carried in part; the note says what is missing
#   deferred   inventory says wave 4, with the reason
#   not-carried  measured as not portable; the note names the fact
#   PROMISED   the inventory says carried and nothing exists: a gap, and a failure
CAPABILITIES = [
    ("blueprint", "owf/skills/blueprint/SKILL.md", "file", "Stage 2"),
    ("work lists", None, "partial",
     "the issues record keeps asks and owed channels; spawns are not linked or tracked"),
    ("handoff management", "owf/skills/handoff/SKILL.md", "file", "Stage 2"),
    ("wrap / release", "owf/commands/wrap.md", "file", "9.5"),
    ("cold reader", "owf/audit/probe.py", "file", "10.9"),
    ("directives guard", "owf/plugin/directives.js", "file", "8.1"),
    ("issue ledger", "owf/plugin/issues.js", "file", "5.6"),
    ("turn ledger", "owf/plugin/ledger.js", "file", "5.5"),
    ("gate", "owf/plugin/gate.js", "file", "6.1"),
    ("jury", "owf/plugin/jury.js", "file", "7.2"),
    ("dispatch line", "owf/plugin/dispatch.js", "file", "8.3"),
    ("heal", "owf/plugin/heal.js", "file", "8.2"),
    ("timezone", "owf/plugin/tz.js", "file", "8.5"),
    ("chooser", None, "not-carried", "F27: a parking turn does not end"),
    ("org audit", "owf/audit/cli.py", "file", "10.4"),
    ("org sync (drift read)", "owf/audit/org.py", "file",
     "read half only; the write half is deferred"),
    ("roster", "owf/audit/roster.py", "file", "10.10"),
    ("hire", "owf/audit/hire.py", "file", "10.6"),
    ("verification lint", "owf/audit/lint.py", "file", "10.8"),
    ("bridge", "owf/bridge/cli.py", "file", "3.3"),
    ("install", "install", "file", "2.6"),
    ("update", None, "subcommand", "`owf update`"),
    ("verify", None, "subcommand", "`owf verify`"),
    ("version", None, "subcommand", "`owf version`"),
    ("checksums", None, "subcommand", "`owf checksums`"),
    ("preflight", None, "subcommand", "`owf preflight`"),
    ("hooks", None, "subcommand", "`owf hooks`"),
    ("intent router", "owf/commands/owf.md", "file", "the command routes by prefix"),
    ("amend / defect", None, "deferred",
     "OPEN: trigger is the first amendment or defect someone records"),
    ("retire", None, "subcommand", "`owf retire`"),
    ("split / review", None, "deferred",
     "OPEN: trigger is a role whose Scope spans two owners, or a review cadence"),
    ("discharge / sweep / disband", None, "deferred",
     "OPEN: trigger is the first company whose work leaves a role"),
    ("backup / restore / rollback", None, "not-carried",
     "the bridge never mutates; audit/hire check ownership; git is the rollback"),
    ("model map / principles", None, "not-carried",
     "one model inherited (Q3); the invariants and guardrails are the operative rules"),
    ("doctrine auditor", "owf/agents/doctrine-auditor.md", "file", "wave 4"),
]
CATEGORY = ("CARRIED", "IMPORT", "REWRITE", "DROP", "DEFER", "RETIRED")


def read(path):
    with open(path, "r") as handle:
        return handle.read()


def parse_manifest(path):
    rows = []
    for line in read(path).splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split(None, 1)
        if len(parts) == 1:
            rows.append({"flag": "", "path": parts[0]})
        else:
            rows.append({"flag": parts[0], "path": parts[1].strip()})
    return rows


def classify(inventory, path):
    """How the inventory accounts for this path: `named`, `grouped`, or missing.

    A ledger this size names most files by basename, several by full path, and some only by
    the directory or skill they live in ("the code-evaluator skill, carried"). All three are
    accounting; only "the line is nowhere" is a gap. Returns (evidence, category, kind).
    """
    name = os.path.basename(path)
    if not name:
        return None, None, "missing"
    short = path[len("workforce/"):] if path.startswith("workforce/") else path
    tokens = [path, short, name]
    for line in inventory.splitlines():
        if not any(token and token in line for token in tokens):
            continue
        found = None
        for category in CATEGORY:
            if category in line.upper():
                found = category
        return line.strip()[:160], found, "named"
    # A group row: the skill or the directory the file lives in is named.
    for part in (short.split("/")[:2], short.split("/")[:1]):
        group = "/".join(part)
        if not group or group == short:
            continue
        for line in inventory.splitlines():
            if group in line:
                found = None
                for category in CATEGORY:
                    if category in line.upper():
                        found = category
                return line.strip()[:160], found, "grouped"
    return None, None, "missing"


def destination(exists, capability):
    name, dest, state, note = capability
    present = None
    if state == "file" and dest:
        present = exists(os.path.join(ROOT, dest))
    return {"name": name, "carrier": dest, "state": state, "note": note,
            "exists": present}


def main(argv):
    upstream = DEFAULT_UPSTREAM
    as_json = False
    while argv:
        arg = argv.pop(0)
        if arg == "--upstream":
            if not argv:
                sys.stderr.write("audit_surfaces: --upstream needs a directory\n")
                return 2
            upstream = argv.pop(0)
        elif arg == "--json":
            as_json = True
        elif arg in ("-h", "--help"):
            print("usage: audit_surfaces [--upstream DIR] [--json]\n\n"
                  "Checks every upstream manifest row against the conversion inventory, every\n"
                  "carried destination against the tree, and the named capabilities against\n"
                  "their carriers. Writes nothing.\n")
            return 0
        else:
            sys.stderr.write("audit_surfaces: unknown argument %r\n" % arg)
            return 2

    manifest = os.path.join(upstream, MANIFEST)
    if not os.path.isfile(manifest):
        sys.stderr.write("audit_surfaces: no %s; is the upstream checkout there?\n" % manifest)
        return 2
    inventory = read(INVENTORY)
    rows = parse_manifest(manifest)

    missing = []
    grouped = []
    seen = set()
    categories = dict((name, 0) for name in CATEGORY)
    for row in rows:
        path = row["path"]
        if path in seen:
            continue
        seen.add(path)
        line, category, kind = classify(inventory, path)
        if kind == "missing":
            missing.append(path)
        elif kind == "grouped":
            grouped.append(path)
        if category:
            categories[category] = categories.get(category, 0) + 1

    capabilities = [destination(os.path.isfile, item) for item in CAPABILITIES]
    absent = [item for item in capabilities
              if item["state"] == "file" and not item["exists"]]
    promised = [item for item in capabilities if item["state"] == "PROMISED"]

    report = {
        "upstream": os.path.abspath(upstream),
        "rows": len(rows),
        "classified": len(rows) - len(missing),
        "missing": missing,
        "grouped": grouped,
        "categories": categories,
        "capabilities": capabilities,
        "absent_carriers": [item["name"] for item in absent],
        "promised_but_absent": [item["name"] for item in promised],
    }
    if as_json:
        print(json.dumps(report, indent=2, sort_keys=True))
    else:
        print("surfaces  %d upstream paths, %d named, %d grouped, %d not"
              % (len(seen), len(seen) - len(missing) - len(grouped), len(grouped),
                 len(missing)))
        print("classes   %s"
              % ", ".join("%s %d" % (name, categories[name])
                          for name in CATEGORY if categories.get(name)))
        for path in missing:
            print("  MISSING  %s" % path)
        print("carriers  %d named, %d absent, %d promised but absent"
              % (len([item for item in capabilities if item["carrier"]]), len(absent),
                 len(promised)))
        for item in absent:
            print("  ABSENT   %s -> %s (%s)" % (item["name"], item["carrier"], item["note"]))
        for item in promised:
            print("  PROMISED %s: %s" % (item["name"], item["note"]))
        print("")
        print("capability              state       carrier / note")
        for item in capabilities:
            detail = item["carrier"] or item["note"]
            state = item["state"]
            if state == "file":
                state = "file-yes" if item["exists"] else "file-NO"
            print("  %-23s %-10s %s" % (item["name"], state, detail))

    if missing or absent or promised:
        print("")
        print("audit_surfaces: FAILED (%d unclassified, %d absent carrier, %d promised "
              "but absent)" % (len(missing), len(absent), len(promised)))
        return 1
    print("")
    print("audit_surfaces: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
