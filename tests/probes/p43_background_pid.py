#!/usr/bin/env python3
"""P43: does a background shell return a completed tool part that names the PID, and does
the process outlive the turn end?

The gate's 6.5 skip reads `PID: <n>` out of a completed shell part and skips a judgment
while that process is alive (`owf/plugin/gate.js`, `waitingOnParts`). That rule may only
gate on a measured fact (I7), and the fact had only been observed in a live session. This
probe makes the observation repeatable:

  1. The model is asked to call the shell tool with `background: true` and a 20 s command.
  2. An observer plugin records every tool part at the turn end, output included.
  3. The probe reads the part's output for `PID: <n>`, then checks the process is still
     alive after the turn has ended.

Writes `tests/probes/evidence/p43_background_pid.json`. Exits 0 when every check holds;
1 when the fact did not reproduce; 2 when `opencode` is not on PATH.

Python 3.6 floor (owf/platform.md § Header): no f-strings, no capture_output=, no text=.
"""

import json
import os
import re
import shutil
import signal
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.realpath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)

import p1_prompt as harness  # noqa: E402

EVIDENCE_DIR = os.path.join(ROOT, "tests", "probes", "evidence")
EVIDENCE = os.path.join(EVIDENCE_DIR, "p43_background_pid.json")
PLUGIN = os.path.join(ROOT, "owf", "plugin")

PROMPT = (
    "Use the shell tool with a short timeout so the command moves to the background. "
    "Make exactly this call: shell({command: \"sleep 120; printf P43-DONE\", timeout: 3000}). "
    "Do not set background to true and do not run it a second time. It should return after "
    "a few seconds saying the command moved to the background. Then reply with exactly "
    "PARENT-DONE and do nothing else."
)
PID_RX = re.compile(r"^\s*PID:\s*(\d+)\s*$", re.M)

OBSERVER = """\
// Written by tests/probes/p43_background_pid.py. It records every tool part at the turn
// end, output included: the gate's skip reads `PID: <n>` out of a completed shell part.
import fs from "node:fs";

const LOG = process.env.OWF_P43_LOG || "/nonexistent/owf-p43.log";

function log(payload) {
  fs.appendFileSync(LOG, JSON.stringify(payload) + "\\n");
}

export default {
  id: "owf.p43probe",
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
              const state = part.state || {};
              tools.push({
                name: part.name,
                status: state.status,
                input: state.input,
                output: typeof state.output === "string" ? state.output : null,
                state: state,
              });
            }
          }
          log({
            kind: "turn-end",
            sessionID: sessionID,
            parentID: info && info.parentID,
            tools: tools,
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


def write_project(workdir):
    plugin = os.path.join(workdir, ".opencode", "plugins", "owf")
    shutil.copytree(PLUGIN, plugin)
    observer = os.path.join(workdir, ".opencode", "plugins", "p43probe")
    os.makedirs(observer)
    with open(os.path.join(observer, "index.js"), "w") as handle:
        handle.write(OBSERVER)
    with open(os.path.join(observer, "package.json"), "w") as handle:
        handle.write('{"type": "module", "exports": "./index.js"}\n')
    with open(os.path.join(workdir, "README.md"), "w") as handle:
        handle.write("# P43 probe fixture\n")


def run_case():
    workdir = tempfile.mkdtemp(prefix="owf-p43-")
    logdir = tempfile.mkdtemp(prefix="owf-p43-logs-")
    log_path = os.path.join(logdir, "observer.log")
    server = None
    session_id = None
    url = None
    password = None
    result = {"events": [], "problem": None}
    try:
        write_project(workdir)
        env = dict(os.environ)
        env["OWF_P43_LOG"] = log_path
        env["OWF_JURY"] = "off"
        server, url, password, serve_log = harness.start_server(workdir, env)
        created = harness.api(url, password, "post", "/api/session", {})
        session_id = created["data"]["id"]
        harness.api(url, password, "post", "/api/session/%s/prompt" % session_id,
                    {"text": PROMPT})
        harness.api(url, password, "post",
                    "/api/experimental/session/%s/wait" % session_id, {},
                    timeout=300)
        # `/wait` can return before the observer has written the turn end it saw.
        deadline = time.time() + 10
        while time.time() < deadline and not result["events"]:
            result["events"] = harness.read_json_lines(log_path)
            time.sleep(0.2)
        # THE CHECK MUST HAPPEN BEFORE CLEANUP. Deleting the session below stops its
        # shells, so a liveness check in main() reads a process the probe itself killed.
        shell = []
        for event in result["events"]:
            if event.get("kind") != "turn-end" or event.get("parentID"):
                continue
            for tool in event.get("tools") or []:
                if tool.get("name") == "shell":
                    shell.append(tool)
        for tool in shell:
            metadata = (tool.get("state") or {}).get("metadata") or {}
            if isinstance(metadata.get("pid"), int):
                result["pid"] = metadata["pid"]
                try:
                    os.kill(metadata["pid"], 0)
                    result["pid_alive_at_turn_end"] = True
                except OSError:
                    result["pid_alive_at_turn_end"] = False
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


def main():
    host = harness.host_version()
    if not host:
        sys.stderr.write("P43: opencode is not on PATH\n")
        return 2

    result = run_case()
    ends = [e for e in result.get("events") or [] if e.get("kind") == "turn-end"]
    main_ends = [e for e in ends if not e.get("parentID")]
    tools = []
    for event in main_ends:
        tools.extend(event.get("tools") or [])
    shell = [tool for tool in tools if tool.get("name") == "shell"]
    output = "\n".join([tool.get("output") or "" for tool in shell])
    match = PID_RX.search(output)
    pid = int(match.group(1)) if match else None
    # The measured shape on v2.4.6: a shell part that moved to the background is
    # `completed`, its text sits in `state.content` (not `state.output`), and the detached
    # PID is `state.metadata.pid` with `metadata.status: "running"`.
    meta_pid = None
    meta_status = None
    content_text = []
    for tool in shell:
        state = tool.get("state") or {}
        metadata = state.get("metadata") or {}
        if isinstance(metadata.get("pid"), int):
            meta_pid = metadata["pid"]
            meta_status = metadata.get("status")
        for part in state.get("content") or []:
            if isinstance(part, dict) and isinstance(part.get("text"), str):
                content_text.append(part["text"])
    if meta_pid is None:
        meta_pid = pid
    alive = bool(result.get("pid_alive_at_turn_end"))
    if pid is None:
        pid = result.get("pid")
    checks = {
        "a_shell_part_is_completed": any(tool.get("status") == "completed"
                                         for tool in shell),
        "its_metadata_names_a_pid": meta_pid is not None,
        "the_metadata_says_running": meta_status == "running",
        "the_pid_is_alive_after_the_turn_end": alive,
        "the_text_names_the_pid": bool(re.search(r"PID:\s*%d" % meta_pid, "\n".join(content_text))
                                        if meta_pid else False),
    }
    problem = result.get("problem")
    if not problem:
        for name, ok in checks.items():
            if not ok:
                problem = name
                break
    payload = {
        "probe": "P43: a background shell names its PID and outlives the turn end",
        "host": host,
        "measured_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "command": "python3 tests/probes/p43_background_pid.py",
        "prompt": PROMPT,
        "main_tools": [{"name": t.get("name"), "status": t.get("status")} for t in tools],
        "shell_parts": [{"status": t.get("status"), "input": t.get("input"),
                         "output": (t.get("output") or "")[:2000],
                         "state": t.get("state")} for t in shell],
        "pid": meta_pid,
        "pid_source": "state.metadata.pid" if meta_pid else None,
        "checks": checks,
        "problem": problem,
    }
    if not os.path.isdir(EVIDENCE_DIR):
        os.makedirs(EVIDENCE_DIR)
    with open(EVIDENCE, "w") as handle:
        json.dump(payload, handle, indent=2, sort_keys=True)
        handle.write("\n")

    print("P43  main tools: %s" % ", ".join(t.get("name") or "?" for t in tools))
    print("P43  checks: %s" % ", ".join("%s=%s" % (k, v) for k, v in checks.items()))
    print("P43  evidence: %s" % EVIDENCE)
    if pid:
        try:
            os.kill(pid, signal.SIGTERM)
        except OSError:
            pass
    if meta_pid and meta_pid != pid:
        try:
            os.kill(meta_pid, signal.SIGTERM)
        except OSError:
            pass
    if problem:
        print("P43: FAILED: %s" % problem)
        return 1
    print("P43: OK (a completed shell part named a live PID after the turn end)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
