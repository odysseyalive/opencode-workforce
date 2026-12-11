#!/usr/bin/env python3
"""P2: tool execution - what `execute.before` and `execute.after` actually carry.

The ledger (5.5) cannot count what it cannot see. Before a per-turn accumulator is written, the
host has to answer, by command:

  1. Does `execute.before` fire for every tool call, and what does it name (tool id, input)?
  2. Does `execute.after` fire once per call, with a status?
  3. Does a successful shell result expose the command's output, and does a failing one expose
     the exit code? The ledger counts `touch` only when something ran and produced a result.
  4. Do the events carry the session id the ledger keys on, and any turn or message id?

Conditions: one private `opencode serve` in a throwaway project holding only this probe's plugin
and a README.md. Three sessions, each asked to use exactly one tool: a shell that succeeds, a
read, and a shell that exits 7. The plugin deep-logs the whole event; the probe reports the field
names it saw rather than asserting a shape the docs only sketch.

Writes `tests/probes/evidence/p2_tool.json`. Exits 0 only when every check holds; exits 2 when
the host cannot be measured.

Python 3.6 floor (`owf/platform.md` § Header): no f-strings, no capture_output=, no text=.
"""

import json
import os
import shutil
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)

import p1_prompt as harness  # noqa: E402  (the server and API helpers, already measured)

EVIDENCE_DIR = os.path.join(os.path.dirname(os.path.dirname(HERE)), "tests", "probes", "evidence")
EVIDENCE = os.path.join(EVIDENCE_DIR, "p2_tool.json")

LOG_NAME = "tool.log"
SERVER_TIMEOUT = 40
TURN_TIMEOUT = 240

PLUGIN = """\
// Written by tests/probes/p2_tool.py. The log path arrives through the environment.
import fs from "node:fs";

const LOG = process.env.OWF_P2_LOG || "/nonexistent/owf-p2-tool.log";

function safe(value) {
  try {
    return JSON.parse(JSON.stringify(value, (key, item) => {
      if (typeof item === "function") return "[function]";
      if (typeof item === "bigint") return String(item);
      return item;
    }));
  } catch (error) {
    return { unloggable: String(error) };
  }
}

function log(kind, event) {
  const record = {
    at: new Date().toISOString(),
    kind: kind,
    event: safe(event),
  };
  fs.appendFileSync(LOG, JSON.stringify(record) + "\\n");
}

export default {
  id: "owf.p2probe",
  async setup(ctx) {
    await ctx.tool.hook("execute.before", (event) => log("before", event));
    await ctx.tool.hook("execute.after", (event) => log("after", event));
  },
};
"""

README = "# P2 probe fixture\n\nThis file exists so the probe can ask for a read.\n"

CASES = (
    (
        "shell-ok",
        "Use the shell tool exactly once, to run this command: printf OWF-P2-OK\n"
        "Do not use any other tool. After it runs, reply with the command's output only.",
        "shell",
        "OWF-P2-OK",
    ),
    (
        "read-ok",
        "Use the read tool exactly once, on the file README.md in the current directory. "
        "Do not use any other tool. After it returns, reply with the file's first line only.",
        "read",
        "P2 probe fixture",
    ),
    (
        "shell-fail",
        "Use the shell tool exactly once, to run this command: sh -c 'exit 7'\n"
        "The command is expected to fail. Do not use any other tool. After it fails, "
        "reply with the word FAILED only.",
        "shell",
        "exit 7",
    ),
    (
        "read-fail",
        "Use the read tool exactly once, on the file missing-p2-file.txt in the current "
        "directory. The file does not exist, so the call is expected to fail. Do not use any "
        "other tool. After it fails, reply with the word MISSING only.",
        "read",
        "missing-p2-file.txt",
    ),
)


def write_project(workdir):
    plugin_dir = os.path.join(workdir, ".opencode", "plugins", "p2probe")
    os.makedirs(plugin_dir)
    with open(os.path.join(plugin_dir, "index.js"), "w") as handle:
        handle.write(PLUGIN)
    with open(os.path.join(workdir, "README.md"), "w") as handle:
        handle.write(README)


def event_text(event):
    try:
        return json.dumps(event, sort_keys=True)
    except (TypeError, ValueError):
        return ""


def run_case(name, prompt):
    workdir = tempfile.mkdtemp(prefix="owf-p2-" + name + "-")
    logdir = tempfile.mkdtemp(prefix="owf-p2-logs-")
    log_path = os.path.join(logdir, LOG_NAME)
    server = None
    session_id = None
    url = None
    password = None
    result = {"case": name, "prompt": prompt, "pass": False, "problem": None}
    try:
        write_project(workdir)
        env = dict(os.environ)
        env["OWF_P2_LOG"] = log_path

        server, url, password, serve_log = harness.start_server(workdir, env)
        created = harness.api(url, password, "post", "/api/session", {})
        session_id = created["data"]["id"]
        harness.api(url, password, "post", "/api/session/%s/prompt" % session_id,
                    {"text": prompt})
        harness.api(url, password, "post", "/api/experimental/session/%s/wait" % session_id,
                    {}, timeout=TURN_TIMEOUT)
        messages = harness.api(url, password, "get",
                               "/api/session/%s/message" % session_id)
        result["assistant_text"] = harness.assistant_text(messages)
        result["serve_log"] = serve_log
        result["entries"] = harness.read_json_lines(log_path)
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


def summarise(entries):
    """The field names the host actually sent, deduplicated, without any model content."""
    before = [e["event"] for e in entries if e.get("kind") == "before"]
    after = [e["event"] for e in entries if e.get("kind") == "after"]
    completed = [e for e in after if e.get("status") == "completed"]
    failed = [e for e in after if e.get("status") == "error"]
    return {
        "before_calls": len(before),
        "after_calls": len(after),
        "statuses": sorted(set(str(e.get("status")) for e in after)),
        "before_fields": sorted(set(k for e in before for k in e.keys())),
        "after_fields": sorted(set(k for e in completed + failed for k in e.keys())),
        "result_fields": sorted(set(
            k for e in completed for k in (e.get("result") or {}).keys())),
        "error_fields": sorted(set(
            k for e in failed for k in (e.get("error") or {}).keys())),
        "tools": sorted(set(str(e.get("tool")) for e in before + after)),
        "session_ids": sorted(set(str(e.get("sessionID")) for e in before + after)),
    }


def check_shell_ok(result):
    entries = result.get("entries") or []
    afters = [e["event"] for e in entries if e.get("kind") == "after"]
    for event in afters:
        if event.get("tool") != "shell" or event.get("status") != "completed":
            continue
        if "OWF-P2-OK" in event_text(event):
            return None
    return "no completed shell event carried the command output"


def check_read_ok(result):
    entries = result.get("entries") or []
    afters = [e["event"] for e in entries if e.get("kind") == "after"]
    for event in afters:
        if event.get("tool") != "read" or event.get("status") != "completed":
            continue
        if "P2 probe fixture" in event_text(event):
            return None
    return "no completed read event carried the file's first line"


def check_shell_fail(result):
    """A nonzero exit is still `status: completed`; the code lives in the result metadata.

    Measured on v2.4.6: `sh -c 'exit 7'` produced status `completed`, metadata.exit 7 and
    output.exitCode 7, with no error object. A ledger that trusted `status` would count a
    failed command as a successful touch and miss the failure entirely.
    """
    entries = result.get("entries") or []
    afters = [e["event"] for e in entries if e.get("kind") == "after"]
    for event in afters:
        if event.get("tool") != "shell":
            continue
        result_block = event.get("result") or {}
        metadata = result_block.get("metadata") or {}
        output = result_block.get("output") or {}
        if metadata.get("exit") == 7 or output.get("exitCode") == 7:
            return None
        if event.get("status") == "error" and "7" in event_text(event):
            return None
    return "no shell event exposed exit code 7 (or the command did not run)"


def check_read_fail(result):
    entries = result.get("entries") or []
    afters = [e["event"] for e in entries if e.get("kind") == "after"]
    for event in afters:
        if event.get("tool") != "read":
            continue
        if event.get("status") == "error":
            return None
        if "missing-p2-file.txt" in event_text(event) and event.get("status") != "completed":
            return None
    return "no failed read event (the host exposed no error branch)"


def main():
    host = harness.host_version()
    if not host:
        sys.stderr.write("P2: opencode is not on PATH; tool hooks cannot be measured\n")
        return 2

    print("P2 tool execution: %s on %s" % (host, sys.platform))
    checks = {
        "shell-ok": check_shell_ok,
        "read-ok": check_read_ok,
        "shell-fail": check_shell_fail,
        "read-fail": check_read_fail,
    }
    results = []
    failures = []
    for name, prompt, _tool, _expected in CASES:
        print("  %-12s " % name, end="")
        sys.stdout.flush()
        result = run_case(name, prompt)
        if result["problem"]:
            problem = result["problem"]
        else:
            problem = checks[name](result)
        result["summary"] = summarise(result.get("entries") or [])
        result["pass"] = problem is None
        result["problem"] = problem
        results.append(result)
        if problem:
            failures.append("%s: %s" % (name, problem))
            print("FAIL  %s" % problem)
        else:
            summary = result["summary"]
            print("ok    (%d before, %d after, tools %s, status %s)"
                  % (summary["before_calls"], summary["after_calls"],
                     ",".join(summary["tools"]), ",".join(summary["statuses"])))

    summaries = [r["summary"] for r in results if r.get("summary")]

    def union(key):
        values = set()
        for summary in summaries:
            values.update(summary.get(key) or [])
        return sorted(values)

    verdict = {
        "before_fires_per_call": all(
            r["summary"]["before_calls"] > 0 and
            r["summary"]["before_calls"] == r["summary"]["after_calls"]
            for r in results if r.get("summary")),
        "after_exposes_status": any("completed" in r["summary"]["statuses"]
                                    for r in results if r.get("summary")),
        "shell_output_visible": not any(
            r["problem"] for r in results if r["case"] == "shell-ok"),
        "read_content_visible": not any(
            r["problem"] for r in results if r["case"] == "read-ok"),
        "failure_exposes_exit_code": not any(
            r["problem"] for r in results if r["case"] == "shell-fail"),
        "tool_error_exposes_error": not any(
            r["problem"] for r in results if r["case"] == "read-fail"),
        "events_carry_session": all(
            r["summary"]["session_ids"] and r["summary"]["session_ids"] != ["None"]
            for r in results if r.get("summary")),
    }
    evidence = {
        "probe": "P2",
        "question": "what do tool execute hooks carry, and is an exit code visible",
        "host": host,
        "ran_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "platform": sys.platform,
        "python": sys.version.split()[0],
        "conditions": {
            "server": "opencode serve --hostname 127.0.0.1 --port 0, one server per case",
            "project": "a throwaway project holding only "
                       ".opencode/plugins/p2probe/index.js and README.md",
            "prompt": "each case asks the model to use exactly one named tool",
            "logging": "both hooks serialise the whole event, functions and bigints named",
            "field lists": "the union over the four cases; a field absent there is absent "
                           "from this host's events",
        },
        "verdict": verdict,
        "field_names": {
            "before": union("before_fields"),
            "after": union("after_fields"),
            "result": union("result_fields"),
            "error": union("error_fields"),
            "statuses": union("statuses"),
        },
        "cases": results,
    }
    if not os.path.isdir(EVIDENCE_DIR):
        os.makedirs(EVIDENCE_DIR)
    with open(EVIDENCE, "w") as handle:
        json.dump(evidence, handle, indent=2, sort_keys=True)
        handle.write("\n")

    print()
    print("field names: before=%s" % ",".join(evidence["field_names"]["before"]))
    print("             after=%s" % ",".join(evidence["field_names"]["after"]))
    print("             result=%s" % ",".join(evidence["field_names"]["result"]))
    print("             error=%s" % ",".join(evidence["field_names"]["error"]))
    print("verdict: hooks paired=%s, status=%s, shell output=%s, read content=%s, "
          "exit code=%s, tool error=%s, session id=%s"
          % (verdict["before_fires_per_call"], verdict["after_exposes_status"],
             verdict["shell_output_visible"], verdict["read_content_visible"],
             verdict["failure_exposes_exit_code"], verdict["tool_error_exposes_error"],
             verdict["events_carry_session"]))
    print("evidence: %s" % os.path.relpath(EVIDENCE, os.path.dirname(os.path.dirname(HERE))))

    if failures:
        print("P2: FAILED")
        for item in failures:
            print("  %s" % item)
        return 1
    print("P2: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
