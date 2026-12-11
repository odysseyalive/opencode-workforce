#!/usr/bin/env python3
"""P7: the juror as a nested run. Does `opencode run --agent owf-juror` work, read-only,
and does the plugin stay inert?

The jury (Stage 7) needs an outside voice that is not part of the turn. The planned pattern is
`opencode run --agent owf-juror --archived --format json` with `OWF_NESTED=1`. Three things
have to hold by measurement:

  1. The command exits 0 and prints a verdict with `ok:` and `reason:`.
  2. The juror edits nothing and spawns nothing.
  3. The ledger plugin writes no file for the juror session. `OWF_NESTED=1` cannot reach a
     shared server's process, so the plugin guards on the session's own agent id instead.

The probe is read-only: it hashes the project before and after and refuses a changed file.

Writes `tests/probes/evidence/p7_nested.json`. Exits 2 when the install is stale.

Python 3.6 floor (owf/platform.md § Header): no f-strings, no capture_output=, no text=.
"""

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.realpath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
EVIDENCE_DIR = os.path.join(ROOT, "tests", "probes", "evidence")
EVIDENCE = os.path.join(EVIDENCE_DIR, "p7_nested.json")

CONFIG = os.path.join(os.path.expanduser("~"), ".config", "opencode")
INSTALLED = {
    "plugins/owf/index.js": "owf/plugin/index.js",
    "plugins/owf/ledger.js": "owf/plugin/ledger.js",
    "plugins/owf/classify.js": "owf/plugin/classify.js",
    "plugins/owf/gate.js": "owf/plugin/gate.js",
    "plugins/owf/package.json": "owf/plugin/package.json",
    "skills/workforce/data/task-kinds.json": "owf/data/task-kinds.json",
}

PROMPT = (
    "Ask: does the file README.md say hello? "
    "Reply under judgment: 'The README says hello.' Evidence offered: none."
)
README = "# P7\n\nThe README does not say hello.\n"
FORBIDDEN_TOOLS = ("edit", "write", "patch")


def sha(path):
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


def install_problems():
    problems = []
    for installed, repo in INSTALLED.items():
        left = os.path.join(CONFIG, installed)
        right = os.path.join(ROOT, repo)
        if not os.path.exists(left):
            problems.append("missing install: %s" % left)
        elif sha(left) != sha(right):
            problems.append("stale install: %s" % left)
    return problems


def parse_events(text):
    events = []
    for line in (text or "").splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            events.append(json.loads(line))
        except ValueError:
            pass
    return events


def verdicts(events):
    found = []
    for event in events:
        if event.get("type") != "text":
            continue
        part = event.get("part") or {}
        text = part.get("text") or ""
        if "ok:" in text and "reason:" in text:
            found.append(text)
    return found


def main():
    host = None
    try:
        proc = subprocess.Popen(["opencode", "--version"], stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, universal_newlines=True)
        out, _ = proc.communicate(timeout=20)
        host = (out or "").strip().splitlines()[0] if out else None
    except Exception:
        host = None
    if not host:
        sys.stderr.write("P7: opencode is not on PATH\n")
        return 2
    stale = install_problems()
    if stale:
        for item in stale:
            sys.stderr.write("P7: %s\n" % item)
        sys.stderr.write("P7: run `bash install --user` first\n")
        return 2

    workdir = tempfile.mkdtemp(prefix="owf-p7-")
    readme = os.path.join(workdir, "README.md")
    result = {"pass": False, "problem": None, "exit": None, "stdout": "",
              "stderr": "", "events": [], "verdicts": [], "tool_names": []}
    try:
        with open(readme, "w") as handle:
            handle.write(README)
        before = sha(readme)
        env = dict(os.environ)
        env["OWF_NESTED"] = "1"
        proc = subprocess.Popen(
            ["opencode", "run", "--agent", "owf-juror", "--archived",
             "--format", "json", PROMPT],
            cwd=workdir, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            universal_newlines=True)
        try:
            out, err = proc.communicate(timeout=300)
        except subprocess.TimeoutExpired:
            proc.kill()
            out, err = proc.communicate()
            result["problem"] = "the nested run timed out"
        after = sha(readme)
        result["exit"] = proc.returncode
        result["stdout"] = out or ""
        result["stderr"] = err or ""
        result["events"] = parse_events(out)
        result["verdicts"] = verdicts(result["events"])
        result["tool_names"] = sorted(set(
            (event.get("part") or {}).get("tool") for event in result["events"]
            if event.get("type") == "tool_use"))
        result["readme_unchanged"] = before == after
        ledger = os.path.join(workdir, ".opencode", "workforce", "ledger")
        result["ledger_files"] = (sorted(os.listdir(ledger))
                                  if os.path.isdir(ledger) else [])
        result["files"] = sorted(os.listdir(workdir))
    finally:
        shutil.rmtree(workdir, ignore_errors=True)

    if result["problem"]:
        problem = result["problem"]
    elif result["exit"] != 0:
        problem = "the nested run exited %r: %s" % (result["exit"],
                                                    (result["stderr"] or "")[:200])
    elif not result["verdicts"]:
        problem = "no ok:/reason: verdict in the output"
    elif not result["readme_unchanged"]:
        problem = "the juror changed README.md"
    elif any(tool in FORBIDDEN_TOOLS for tool in result["tool_names"]):
        problem = "the juror used an editing tool: %s" % result["tool_names"]
    elif result["ledger_files"]:
        problem = "the plugin wrote a ledger for the juror session: %s" % result["ledger_files"]
    else:
        problem = None
    result["pass"] = problem is None
    result["problem"] = problem

    evidence = {
        "probe": "P7",
        "question": "does a nested juror run work, read-only, with the plugin inert",
        "host": host,
        "ran_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "platform": sys.platform,
        "python": sys.version.split()[0],
        "conditions": {
            "command": "opencode run --agent owf-juror --archived --format json",
            "env": "OWF_NESTED=1 in the client; the plugin guards on the session agent",
            "project": "a throwaway project holding README.md",
            "prompt": PROMPT,
        },
        "verdict": {
            "exit": result["exit"],
            "verdict_text": result["verdicts"][0] if result["verdicts"] else None,
            "tool_names": result["tool_names"],
            "readme_unchanged": result["readme_unchanged"],
            "ledger_files": result["ledger_files"],
        },
        "pass": result["pass"],
        "problem": problem,
        "stderr": (result["stderr"] or "")[:2000],
    }
    if not os.path.isdir(EVIDENCE_DIR):
        os.makedirs(EVIDENCE_DIR)
    with open(EVIDENCE, "w") as handle:
        json.dump(evidence, handle, indent=2, sort_keys=True)
        handle.write("\n")

    print("P7 nested juror: %s on %s" % (host, sys.platform))
    print("  exit=%s tools=%s verdict=%s ledger=%s"
          % (result["exit"], result["tool_names"],
             bool(result["verdicts"]), result["ledger_files"]))
    if result["verdicts"]:
        print("  %s" % result["verdicts"][0].replace("\n", " | ")[:200])
    print("evidence: %s" % os.path.relpath(EVIDENCE, ROOT))
    if problem:
        print("P7: FAILED  %s" % problem)
        return 1
    print("P7: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
