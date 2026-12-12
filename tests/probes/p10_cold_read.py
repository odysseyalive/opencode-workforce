#!/usr/bin/env python3
"""P10: does a project-scope agent run cold, and what does a wrong permissions block do?

10.9's two facts. `owf hire` writes `.opencode/agents/<role>.md` in the project, and
`owf hire --probe` runs it through `opencode run --standalone --agent <role>`. Nothing had
measured whether the host discovers an agent at project scope, or what a hand edit to its
`permissions:` block does.

Case `list-form`: the file `owf hire` writes (a list of {action, resource, effect}) is
discovered; the session uses the `read` tool and replies with the fixture's token.
Case `map-form`: the same file with `permissions: {read: allow}` is not discovered at all;
the run reports `Agent not found`, so the agent vanishes rather than losing one permission.

Writes `tests/probes/evidence/p10_cold_read.json`. Exits 2 when `opencode` is not on PATH.

Python 3.6 floor (owf/platform.md § Header): no f-strings, no capture_output=, no text=.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.realpath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)

from owf.audit import probe  # noqa: E402

EVIDENCE_DIR = os.path.join(ROOT, "tests", "probes", "evidence")
EVIDENCE = os.path.join(EVIDENCE_DIR, "p10_cold_read.json")
TOKEN = "ORANGE-7413"
ASK = ("Read notes.md with the read tool and reply with the token it holds, and "
       "nothing else.")

LIST_FORM = """\
---
description: A cold reader for one measurement. Read the notes and report.
mode: subagent
permissions:
  - action: "*"
    resource: "*"
    effect: "deny"
  - action: "read"
    resource: "*"
    effect: "allow"
  - action: "grep"
    resource: "*"
    effect: "allow"
  - action: "glob"
    resource: "*"
    effect: "allow"
---
## Scope

- IN: notes.md
- OUT: README.md

# Cold probe

You are a cold reader. Use the read tool to open notes.md and reply with the token it holds,
and nothing else.
"""

MAP_FORM = LIST_FORM.replace(
    """permissions:
  - action: "*"
    resource: "*"
    effect: "deny"
  - action: "read"
    resource: "*"
    effect: "allow"
  - action: "grep"
    resource: "*"
    effect: "allow"
  - action: "glob"
    resource: "*"
    effect: "allow"
""", """permissions:
  read: allow
  grep: allow
  glob: allow
""")


def host_version():
    try:
        proc = subprocess.Popen(["opencode", "--version"], stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, universal_newlines=True)
        out, err = proc.communicate(timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return (out or err).strip()


def write(path, text):
    directory = os.path.dirname(path)
    if directory and not os.path.isdir(directory):
        os.makedirs(directory)
    with open(path, "w") as handle:
        handle.write(text)


def case(workdir, slug, body, ask, timeout):
    path = os.path.join(workdir, ".opencode", "agents", slug + ".md")
    write(path, body)
    start = time.time()
    result = probe.run_once(workdir, slug, ask, timeout)
    result["workdir"] = workdir
    could_act, reason = probe.judge(result, probe.scope_in(body))
    parse = result.get("parse") or {}
    return {
        "slug": slug,
        "shape": probe.permissions_shape(probe.frontmatter(body)),
        "could_act": could_act,
        "reason": reason,
        "exit": result.get("exit"),
        "seconds": round(time.time() - start, 1),
        "tools": [{"tool": tool.get("tool"), "status": tool.get("status")}
                  for tool in parse.get("tools") or []],
        "reply": parse.get("reply"),
        "errors": parse.get("errors"),
        "cost": parse.get("cost"),
        "tokens": parse.get("tokens"),
    }


def main():
    version = host_version()
    if version is None:
        sys.stderr.write("P10: opencode is not on PATH; the run cannot be measured\n")
        return 2

    workdir = tempfile.mkdtemp(prefix="owf-p8-")
    try:
        write(os.path.join(workdir, "notes.md"),
              "# notes\n\nThe token is %s.\n" % TOKEN)
        listed = case(workdir, "coldprobe", LIST_FORM, ASK, 180)
        mapped = case(workdir, "mapform", MAP_FORM, ASK, 120)
    finally:
        shutil.rmtree(workdir, ignore_errors=True)

    listed_ok = (listed["could_act"]
                 and listed["exit"] == 0
                 and any(tool["tool"] == "read" and tool["status"] == "completed"
                         for tool in listed["tools"])
                 and TOKEN in (listed["reply"] or ""))
    vanished = (not mapped["could_act"]
                and "Agent not found" in (mapped["reason"] or ""))
    result = {
        "probe": "P10 cold read: project-scope agent discovery, and the permissions shape the host reads",
        "host": version,
        "measured_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "ask": ASK,
        "cases": {"list_form": listed, "map_form": mapped},
        "checks": {
            "list_form_ran_a_tool_and_answered": listed_ok,
            "map_form_was_not_discovered": vanished,
        },
    }
    if not os.path.isdir(EVIDENCE_DIR):
        os.makedirs(EVIDENCE_DIR)
    with open(EVIDENCE, "w") as handle:
        json.dump(result, handle, indent=2, sort_keys=True)
        handle.write("\n")

    print("P10 list-form: could_act=%s tools=%s reply=%r"
          % (listed["could_act"], [t["tool"] for t in listed["tools"]],
             listed["reply"]))
    print("P10 map-form:  could_act=%s reason=%r"
          % (mapped["could_act"], mapped["reason"]))
    print("P10 evidence:  %s" % EVIDENCE)
    if not (listed_ok and vanished):
        print("P10: FAILED")
        return 1
    print("P10: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
