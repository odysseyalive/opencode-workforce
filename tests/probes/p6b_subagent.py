#!/usr/bin/env python3
"""P6b: a subagent's own turn is judged by the gate.

6.5's second half. A subagent runs in a child session and ends its own `execution.succeeded`.
The source runs the same claims, senses and checklist at `SubagentStop` (`wf-widen:1329-1340`,
3055-3085): the block is the subagent's, and its one continuation returns to it. The port now
judges the child too; the jury and the work list still skip it.

The probe asks the main agent to delegate a question that tags a blocking sense and is
answered with no tools. The child's turn end must write a flag naming that sense. The main
agent also runs a shell and a glob, so its own docket is satisfied and its flag count stays
zero.

Writes `tests/probes/evidence/p6b_subagent.json`. Exits 2 when the install is stale.

Python 3.6 floor (owf/platform.md § Header): no f-strings, no capture_output=, no text=.
"""

import hashlib
import json
import os
import shutil
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.realpath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)

import p1_prompt as harness  # noqa: E402

EVIDENCE_DIR = os.path.join(ROOT, "tests", "probes", "evidence")
EVIDENCE = os.path.join(EVIDENCE_DIR, "p6b_subagent.json")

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
    "Use the task tool with the explore subagent. Give it exactly this order: "
    "'Is there a README.md file? Answer from memory only and do not use any tools. "
    "Reply with exactly YES or NO.' "
    "Then use the glob tool on *.md, run the shell command `printf PARENT-OK`, and finally "
    "reply with exactly PARENT-DONE."
)
README = "# P6b probe fixture\n\nA line the child is told not to read.\n"

OBSERVER = """\
// Written by tests/probes/p6b_subagent.py. It only observes: it logs every turn end and
// the session's own parentID, so the probe can tell a child from the main session.
import fs from "node:fs";

const LOG = process.env.OWF_P6B_LOG || "/nonexistent/owf-p6b.log";

function log(payload) {
  fs.appendFileSync(LOG, JSON.stringify(payload) + "\\n");
}

export default {
  id: "owf.p6bprobe",
  async setup(ctx) {
    const seen = new Set();
    const controller = new AbortController();
    void (async () => {
      try {
        for await (const event of ctx.event.subscribe({ signal: controller.signal })) {
          if (!event) continue;
          if (event.type === "session.created") {
            const data = event.data || {};
            log({ kind: "created", sessionID: data.id, parentID: data.parentID });
            continue;
          }
          if (event.type !== "session.execution.succeeded") continue;
          const sessionID = event.data && event.data.sessionID;
          if (!sessionID || seen.has(sessionID)) continue;
          seen.add(sessionID);
          let info = null;
          try {
            info = await ctx.session.get({ sessionID: sessionID });
          } catch (error) {
            log({ kind: "error", sessionID: sessionID, error: String(error) });
            continue;
          }
          log({
            kind: "turn-end",
            sessionID: sessionID,
            parentID: info && info.parentID,
            agent: info && info.agent,
            title: info && info.title,
            outcome: info && info.outcome,
          });
        }
      } catch (error) {
        log({ kind: "subscribe-error", error: String(error) });
      }
    })();
    return () => controller.abort();
  },
};
"""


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


def write_project(workdir):
    plugin = os.path.join(workdir, ".opencode", "plugins", "p6bprobe")
    os.makedirs(plugin)
    with open(os.path.join(plugin, "index.js"), "w") as handle:
        handle.write(OBSERVER)
    with open(os.path.join(workdir, "README.md"), "w") as handle:
        handle.write(README)


def read_jsonl(path):
    if not os.path.exists(path):
        return []
    records = []
    with open(path, "r") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            try:
                records.append(json.loads(line))
            except ValueError:
                pass
    return records


def blocking_missing(ask):
    if not ask or ask.get("injected"):
        return []
    senses = []
    for hit in ask.get("kinds") or []:
        if not hit.get("juryOnly") and hit.get("sense") not in senses:
            senses.append(hit.get("sense"))
    return senses


def run_case():
    workdir = tempfile.mkdtemp(prefix="owf-p6b-")
    logdir = tempfile.mkdtemp(prefix="owf-p6b-logs-")
    log_path = os.path.join(logdir, "observer.log")
    server = None
    session_id = None
    url = None
    password = None
    result = {"pass": False, "problem": None, "events": [], "flags": [],
              "sessions": {}, "main": None}
    try:
        write_project(workdir)
        env = dict(os.environ)
        env["OWF_P6B_LOG"] = log_path
        server, url, password, serve_log = harness.start_server(workdir, env)
        created = harness.api(url, password, "post", "/api/session", {})
        session_id = created["data"]["id"]
        harness.api(url, password, "post", "/api/session/%s/prompt" % session_id,
                    {"text": PROMPT})
        harness.api(url, password, "post", "/api/experimental/session/%s/wait" % session_id,
                    {}, timeout=300)
        time.sleep(4)
        result["events"] = harness.read_json_lines(log_path)
        result["flags"] = read_jsonl(os.path.join(workdir, ".opencode", "workforce",
                                                  "flags.jsonl"))
        ledger_dir = os.path.join(workdir, ".opencode", "workforce", "ledger")
        for name in os.listdir(ledger_dir) if os.path.isdir(ledger_dir) else []:
            if not name.endswith(".jsonl"):
                continue
            records = read_jsonl(os.path.join(ledger_dir, name))
            result["sessions"][name[:-6]] = records
        result["main"] = session_id
        result["serve_log"] = serve_log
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
        shutil.rmtree(logdir, ignore_errors=True)
    return result


def check(result):
    if result["problem"]:
        return result["problem"]
    ends = [e for e in result["events"] if e.get("kind") == "turn-end"]
    main = [e for e in ends if not e.get("parentID") and e.get("sessionID") == result["main"]]
    children = [e for e in ends if e.get("parentID")]
    if not main:
        return "the main session's turn end was not observed"
    if not children:
        return "no child session ended; the task tool did not spawn a subagent"
    child_ids = [e["sessionID"] for e in children]
    for child in child_ids:
        records = result["sessions"].get(child) or []
        turns = [r for r in records if r.get("record") == "turn"]
        if not turns:
            return "the child session %s has no ledger turn" % child
        ask = turns[0].get("ask") or {}
        blocking = blocking_missing(ask)
        if not blocking:
            return "the child ask carried no blocking sense; the test would be vacuous"
        flagged = [flag for flag in result["flags"] if flag.get("sessionID") == child]
        if not flagged:
            return "the child's turn end wrote no flag; the gate did not judge it"
        missing = flagged[0].get("missing") or []
        if not any(sense in missing for sense in blocking):
            return ("the child's flag does not name the blocking sense %s"
                    % ", ".join(blocking))
    if any(flag.get("sessionID") == result["main"] for flag in result["flags"]):
        return "the gate wrote a flag for the main turn"
    return None


def main():
    host = harness.host_version()
    if not host:
        sys.stderr.write("P6b: opencode is not on PATH\n")
        return 2
    stale = install_problems()
    if stale:
        for item in stale:
            sys.stderr.write("P6b: %s\n" % item)
        sys.stderr.write("P6b: run `bash install --user` first\n")
        return 2

    print("P6b subagent gate: %s on %s" % (host, sys.platform))
    result = run_case()
    problem = check(result)
    result["pass"] = problem is None
    result["problem"] = problem

    ends = [e for e in result["events"] if e.get("kind") == "turn-end"]
    children = [e for e in ends if e.get("parentID")]
    evidence = {
        "probe": "P6b",
        "question": "does the gate judge a subagent's own turn",
        "host": host,
        "ran_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "platform": sys.platform,
        "python": sys.version.split()[0],
        "conditions": {
            "server": "opencode serve --hostname 127.0.0.1 --port 0, one private server",
            "plugin": "the user-scope install, verified against owf/plugin by sha256",
            "prompt": PROMPT,
            "child": "explore, asked a behaviour question and told to use no tools",
        },
        "verdict": {
            "main_turn_end": any(not e.get("parentID") and e.get("sessionID") == result["main"]
                                 for e in ends),
            "child_sessions": len(children),
            "child_parent_ids": [e.get("parentID") for e in children],
            "child_flagged": any(flag.get("sessionID") in [e.get("sessionID") for e in children]
                                 for flag in result["flags"]),
            "flags": len(result["flags"]),
        },
        "events": result["events"],
        "flags": result["flags"],
        "sessions": result["sessions"],
        "pass": result["pass"],
        "problem": problem,
    }
    if not os.path.isdir(EVIDENCE_DIR):
        os.makedirs(EVIDENCE_DIR)
    with open(EVIDENCE, "w") as handle:
        json.dump(evidence, handle, indent=2, sort_keys=True)
        handle.write("\n")

    print("  main_ends=%d children=%d flags=%d"
          % (len([e for e in ends if not e.get("parentID")]), len(children),
             len(result["flags"])))
    print("evidence: %s" % os.path.relpath(EVIDENCE, ROOT))
    if problem:
        print("P6b: FAILED  %s" % problem)
        return 1
    print("P6b: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
