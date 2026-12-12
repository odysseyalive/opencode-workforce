#!/usr/bin/env python3
"""P6c: can a turn end while its own work is still running?

6.5's background half. The upstream spares a Stop that holds a running agent, because a turn
that is waiting has run nothing and the gate would fail it by construction. This port asks
the question the exemption rests on, on this host: at `session.execution.succeeded`, is any
tool part still `running`?

The probe runs a turn that calls the `task` tool and then a slow shell, in a throwaway
project holding a copy of the repository's own plugin plus a small observer. The observer
reads the session context at every turn end and counts tool parts whose state is still
`running`, so the answer is measured rather than assumed from the tool being synchronous.

If the count is always zero, the waiting state cannot occur at the event the gate uses, and
the gate's skip is a defensive no-op rather than a rule doing work. That is the finding, and
`owf/platform.md` records it as F14.

Writes `tests/probes/evidence/p6c_background.json`. Exits 2 when `opencode` is not on PATH.

Python 3.6 floor (owf/platform.md § Header): no f-strings, no capture_output=, no text=.
"""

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
EVIDENCE = os.path.join(EVIDENCE_DIR, "p6c_background.json")
PLUGIN = os.path.join(ROOT, "owf", "plugin")
TASK_KINDS = os.path.join(ROOT, "owf", "data", "task-kinds.json")

PROMPT = (
    "Use the task tool with the explore subagent. Give it exactly this order: "
    "'Read README.md and reply with its first line.' "
    "Then run the shell command `sleep 3 && printf done`. "
    "Finally reply with exactly PARENT-DONE."
)
README = "# P6c probe fixture\n\nThe first line of this file is the answer.\n"

OBSERVER = """\
// Written by tests/probes/p6c_background.py. It only observes: at every turn end it counts
// the session's tool parts whose state is still `running`, which is the state the gate's
// 6.5 skip exists for.
import fs from "node:fs";

const LOG = process.env.OWF_P6C_LOG || "/nonexistent/owf-p6c.log";

function log(payload) {
  fs.appendFileSync(LOG, JSON.stringify(payload) + "\\n");
}

export default {
  id: "owf.p6cprobe",
  async setup(ctx) {
    const seen = new Set();
    const controller = new AbortController();
    void (async () => {
      try {
        for await (const event of ctx.event.subscribe({ signal: controller.signal })) {
          if (!event || event.type !== "session.execution.succeeded") continue;
          const sessionID = event.data && event.data.sessionID;
          if (!sessionID || seen.has(sessionID)) continue;
          seen.add(sessionID);
          let info = null;
          let messages = [];
          try {
            info = await ctx.session.get({ sessionID: sessionID });
            messages = await ctx.session.context({ sessionID: sessionID });
          } catch (error) {
            log({ kind: "error", sessionID: sessionID, error: String(error) });
            continue;
          }
          const tools = [];
          for (const message of messages || []) {
            for (const part of message.content || []) {
              if (!part || part.type !== "tool") continue;
              tools.push({
                name: part.name,
                status: part.state && part.state.status,
              });
            }
          }
          log({
            kind: "turn-end",
            sessionID: sessionID,
            parentID: info && info.parentID,
            agent: info && info.agent,
            tools: tools,
            running: tools.filter((tool) => tool.status === "running").length,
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


def write_project(workdir):
    plugin = os.path.join(workdir, ".opencode", "plugins", "owf")
    shutil.copytree(PLUGIN, plugin)
    observer = os.path.join(workdir, ".opencode", "plugins", "p6cprobe")
    os.makedirs(observer)
    with open(os.path.join(observer, "index.js"), "w") as handle:
        handle.write(OBSERVER)
    with open(os.path.join(observer, "package.json"), "w") as handle:
        handle.write('{"type": "module", "exports": "./index.js"}\n')
    with open(os.path.join(workdir, "README.md"), "w") as handle:
        handle.write(README)


def run_case():
    workdir = tempfile.mkdtemp(prefix="owf-p6c-")
    logdir = tempfile.mkdtemp(prefix="owf-p6c-logs-")
    log_path = os.path.join(logdir, "observer.log")
    server = None
    session_id = None
    url = None
    password = None
    result = {"events": [], "flags": [], "ledger": {}, "problem": None}
    try:
        write_project(workdir)
        env = dict(os.environ)
        env["OWF_P6C_LOG"] = log_path
        env["OWF_TASK_KINDS"] = TASK_KINDS
        env["OWF_JURY"] = "off"
        server, url, password, serve_log = harness.start_server(workdir, env)
        created = harness.api(url, password, "post", "/api/session", {})
        session_id = created["data"]["id"]
        harness.api(url, password, "post", "/api/session/%s/prompt" % session_id,
                    {"text": PROMPT})
        harness.api(url, password, "post",
                    "/api/experimental/session/%s/wait" % session_id, {},
                    timeout=300)
        time.sleep(4)
        result["events"] = harness.read_json_lines(log_path)
        result["flags"] = read_jsonl(os.path.join(workdir, ".opencode", "workforce",
                                                  "flags.jsonl"))
        ledger_dir = os.path.join(workdir, ".opencode", "workforce", "ledger")
        for name in os.listdir(ledger_dir) if os.path.isdir(ledger_dir) else []:
            if name.endswith(".jsonl"):
                result["ledger"][name[:-6]] = read_jsonl(
                    os.path.join(ledger_dir, name))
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
    main = [e for e in ends if not e.get("parentID")]
    if not main:
        return "no main turn end was observed"
    if not any(e.get("running") for e in ends):
        pass  # the finding, asserted in main()
    tools = []
    for event in main:
        tools.extend(event.get("tools") or [])
    names = [tool.get("name") for tool in tools]
    if "task" not in names and "subagent" not in names:
        return "the main turn never called the task tool (%s)" % names
    if not [name for name in names if name == "shell"]:
        return "the main turn never ran the slow shell (%s)" % names
    return None


def main():
    host = harness.host_version()
    if not host:
        sys.stderr.write("P6c: opencode is not on PATH\n")
        return 2

    result = run_case()
    problem = check(result)
    ends = [e for e in result.get("events") or [] if e.get("kind") == "turn-end"]
    running = [e for e in ends if e.get("running")]
    main_ends = [e for e in ends if not e.get("parentID")]
    tools = []
    for event in main_ends:
        tools.extend(event.get("tools") or [])
    # The main turn's own gate: work opens touch through the shell, so a flag here would be
    # a false block and is reported separately from the running-part count.
    flagged = [flag for flag in result.get("flags") or []
               if flag.get("sessionID") == result.get("main")]

    payload = {
        "probe": "P6c: can a turn end while its own work is still running",
        "host": host,
        "measured_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "prompt": PROMPT,
        "turn_ends": ends,
        "main_tools": tools,
        "turn_ends_with_a_running_part": len(running),
        "flags_for_the_main_turn": flagged,
        "problem": problem,
    }
    if not os.path.isdir(EVIDENCE_DIR):
        os.makedirs(EVIDENCE_DIR)
    with open(EVIDENCE, "w") as handle:
        json.dump(payload, handle, indent=2, sort_keys=True)
        handle.write("\n")

    print("P6c  turn ends: %d (%d main, %d child)"
          % (len(ends), len(main_ends), len(ends) - len(main_ends)))
    print("P6c  main tools: %s" % ", ".join(tool.get("name") or "?" for tool in tools))
    print("P6c  turn ends with a running part: %d" % len(running))
    print("P6c  flags for the main turn: %d" % len(flagged))
    print("P6c  evidence: %s" % EVIDENCE)
    if problem:
        print("P6c: FAILED: %s" % problem)
        return 1
    if running:
        print("P6c: a turn did end with a running part; the skip is reachable")
        return 0
    print("P6c: OK (the waiting state did not occur at any turn end)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
