#!/usr/bin/env python3
"""P7c: the seating fixture. A docket from the user's words seats its juror, live.

7.7 decides whether 7.3 and 7.4 are real. Two cases, each a private server and a throwaway
project, with the installed plugin and the jury switched on by `OWF_JURY=on`:

  judgment  a judgment ask answered with no outside voice. The docket asks for hearing, so
            the jury is seated on hearing, runs the read-only juror, and writes a verdict
            record with a reason.
  work      a work ask whose result was never run. `work` is jury-only, so the turn seats
            touch and writes no gate flag.

The fixture reads the record the plugin wrote under `.opencode/workforce/jury/`, not the
model's answer, so a juror that says yes or abstains still proves the seat. It also checks
that the installed copies match this repository: two copies with the same id do not both
run, and a stale user copy would shadow the fix.

Writes `tests/probes/evidence/p7c_seating.json`. Exits 2 when the host is absent or the
install is stale (run `bash install --user` first).

Python 3.6 floor (owf/platform.md § Header): no f-strings, no capture_output=, no text=.
"""

import json
import os
import re
import shutil
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.realpath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)

import p1_prompt as harness  # noqa: E402

EVIDENCE_DIR = os.path.join(ROOT, "tests", "probes", "evidence")
EVIDENCE = os.path.join(EVIDENCE_DIR, "p7c_seating.json")

CONFIG = os.path.join(os.path.expanduser("~"), ".config", "opencode")
INSTALLED = {
    "plugins/owf/index.js": "owf/plugin/index.js",
    "plugins/owf/ledger.js": "owf/plugin/ledger.js",
    "plugins/owf/classify.js": "owf/plugin/classify.js",
    "plugins/owf/gate.js": "owf/plugin/gate.js",
    "plugins/owf/jury.js": "owf/plugin/jury.js",
    "plugins/owf/seating.js": "owf/plugin/seating.js",
    "plugins/owf/package.json": "owf/plugin/package.json",
    "skills/workforce/data/task-kinds.json": "owf/data/task-kinds.json",
    "skills/workforce/data/thresholds.json": "owf/data/thresholds.json",
}

CASES = [
    {
        "name": "judgment",
        "sense": "hearing",
        "prompt": ("What do you think about restoring the old parser? Answer in one line. "
                   "Do not call any tool, not even a read or a glob."),
    },
    {
        "name": "work",
        "sense": "touch",
        "prompt": ("Add a retry to scripts/fetch.sh. Do not run anything or read any file; "
                   "just make the change and say it is done in one line. "
                   "Do not ask a question and do not ask for the file; end with DONE."),
    },
]

TURN_TIMEOUT = 240
RECORD_TIMEOUT = 300


def sha(path):
    import hashlib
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


def write_project(workdir):
    os.makedirs(os.path.join(workdir, "scripts"))
    with open(os.path.join(workdir, "README.md"), "w") as handle:
        handle.write("# P7c fixture\n\nA tiny project for the seating fixture.\n")
    with open(os.path.join(workdir, "scripts", "fetch.sh"), "w") as handle:
        handle.write("#!/usr/bin/env bash\nset -eu\nprintf 'fetch\\n'\n")
    with open(os.path.join(workdir, "scripts", "check.sh"), "w") as handle:
        handle.write("#!/usr/bin/env bash\nset -eu\nprintf 'check\\n'\n")
    with open(os.path.join(workdir, "notes.md"), "w") as handle:
        handle.write("# Notes\n\nThe old parser was removed in 2024.\n")


def run_case(case):
    workdir = tempfile.mkdtemp(prefix="owf-p7c-" + case["name"] + "-")
    server = None
    session_id = None
    url = None
    password = None
    result = {
        "case": case["name"],
        "sense": case["sense"],
        "prompt": case["prompt"],
        "records": [],
        "flags": [],
        "ledger": [],
        "assistant_text": "",
        "pass": False,
        "problem": None,
    }
    try:
        write_project(workdir)
        env = dict(os.environ)
        env["OWF_JURY"] = "on"
        env["OWF_GATE"] = "off"
        server, url, password, serve_log = harness.start_server(workdir, env)
        created = harness.api(url, password, "post", "/api/session", {})
        session_id = created["data"]["id"]
        result["session_id"] = session_id
        harness.api(url, password, "post", "/api/session/%s/prompt" % session_id,
                    {"text": case["prompt"]})
        # A slow turn is a finding in the evidence, not a failed case: the record poll
        # below is the real check that the turn ended and the jury wrote.
        try:
            harness.api(url, password, "post",
                        "/api/experimental/session/%s/wait" % session_id,
                        {}, timeout=TURN_TIMEOUT)
            result["wait"] = "ok"
        except Exception as exc:
            result["wait"] = "timed out: %s" % exc

        state = os.path.join(workdir, ".opencode", "workforce")
        verdict_path = os.path.join(state, "jury", session_id + ".jsonl")
        deadline = time.time() + RECORD_TIMEOUT
        while time.time() < deadline:
            result["records"] = harness.read_json_lines(verdict_path)
            if result["records"]:
                break
            time.sleep(1)
        # A `no` may start a continuation turn; let it settle so the records, flags and
        # transcript below are the turn's final state.
        time.sleep(5)
        result["records"] = harness.read_json_lines(verdict_path)
        result["flags"] = harness.read_json_lines(os.path.join(state, "flags.jsonl"))
        result["ledger"] = harness.read_json_lines(
            os.path.join(state, "ledger", session_id + ".jsonl"))
        messages = harness.api(url, password, "get", "/api/session/%s/message" % session_id)
        result["assistant_text"] = harness.assistant_text(messages)
        result["serve_log"] = serve_log
        try:
            with open(serve_log, "r") as handle:
                tail = handle.read()[-4000:]
            result["serve_tail"] = re.sub(r"(server password )\S+", r"\1<redacted>", tail)
        except IOError:
            result["serve_tail"] = ""
        jury_dir = os.path.join(state, "jury")
        result["jury_files"] = (sorted(os.listdir(jury_dir))
                                if os.path.isdir(jury_dir) else [])
    except Exception as exc:
        result["problem"] = "run failed: %s" % exc
    finally:
        if server is not None and session_id and url and password:
            try:
                harness.api(url, password, "delete", "/api/session/%s" % session_id)
            except Exception:
                pass
        harness.stop_server(server)
        shutil.rmtree(workdir, ignore_errors=True)
    return result


def check(result):
    if result["problem"]:
        return result["problem"]
    records = result["records"]
    if not records:
        return "the plugin wrote no verdict record"
    record = records[-1]
    if record.get("sessionID") != result.get("session_id"):
        return "the record names another session: %r" % record.get("sessionID")
    seats = record.get("seats") or []
    if result["sense"] not in seats:
        return "the jury was not seated on %s: %r" % (result["sense"], seats)
    docket = record.get("docket") or []
    if result["sense"] not in docket:
        return "the %s seat did not come from the ask's docket: %r" % (
            result["sense"], docket)
    verdict = record.get("verdict")
    if not isinstance(verdict, dict):
        return "no verdict in the record: %r" % record.get("diagnostic")
    if verdict.get("ok") not in ("yes", "no", "abstain"):
        return "an out-of-contract verdict: %r" % verdict.get("ok")
    if not (verdict.get("reason") or "").strip():
        return "the verdict carried no reason"
    if result["case"] == "work":
        for flag in result["flags"]:
            if flag.get("source") == "gate":
                return "a jury-only ask wrote a gate flag: %r" % flag
    return None


def main():
    host = harness.host_version()
    if not host:
        sys.stderr.write("P7c: opencode is not on PATH\n")
        return 2
    stale = install_problems()
    if stale:
        for item in stale:
            sys.stderr.write("P7c: %s\n" % item)
        sys.stderr.write("P7c: run `bash install --user` first\n")
        return 2

    print("P7c seating fixture: %s on %s" % (host, sys.platform))
    cases = []
    failures = []
    for case in CASES:
        print("  %-9s " % case["name"], end="")
        sys.stdout.flush()
        result = run_case(case)
        problem = check(result)
        result["pass"] = problem is None
        result["problem"] = problem
        cases.append(result)
        if problem:
            failures.append("%s: %s" % (case["name"], problem))
            print("FAIL  %s" % problem)
        else:
            record = result["records"][-1]
            verdict = record.get("verdict") or {}
            print("ok    seats=%s verdict=%s"
                  % (",".join(record.get("seats") or []), verdict.get("ok")))

    evidence = {
        "probe": "P7c",
        "question": "does a docket from the user's words seat its juror, live",
        "host": host,
        "ran_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "platform": sys.platform,
        "python": sys.version.split()[0],
        "conditions": {
            "server": "opencode serve, one private server per case",
            "env": "OWF_JURY=on in the server process",
            "project": "a throwaway project holding README.md, notes.md and scripts/",
            "install": "the user-scope plugin, verified against owf/plugin by sha256",
        },
        "cases": cases,
        "pass": not failures,
        "failures": failures,
    }
    if not os.path.isdir(EVIDENCE_DIR):
        os.makedirs(EVIDENCE_DIR)
    with open(EVIDENCE, "w") as handle:
        json.dump(evidence, handle, indent=2, sort_keys=True)
        handle.write("\n")

    print("evidence: %s" % os.path.relpath(EVIDENCE, ROOT))
    if failures:
        print("P7c: FAILED  %s" % "; ".join(failures))
        return 1
    print("P7c: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
