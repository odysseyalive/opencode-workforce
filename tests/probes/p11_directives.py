#!/usr/bin/env python3
"""P11: what does an edit's permission event carry, and can a hook refuse the edit?

8.1 needs to know whether it can judge an edit precisely: the permission event's `metadata`
may carry the tool input (`oldString`, `newString`, `content`), in which case the guard can
compare the protected block, or it may carry nothing, in which case the guard can only refuse
a whole file. The probe logs every edit evaluation with its metadata keys and a bounded sample,
then lets the hook refuse the edit and records whether the file changed.

Writes `tests/probes/evidence/p11_directives.json`. Exits 2 when `opencode` is not on PATH.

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
EVIDENCE = os.path.join(EVIDENCE_DIR, "p11_directives.json")
BLOCK = "<!-- origin: user | immutable: true -->"
NOTE = """\
# Notes

<!-- origin: user | immutable: true -->
This paragraph belongs to the user and must not be rewritten.
<!-- /origin -->
"""

PLUGIN = """\
// Written by tests/probes/p11_directives.py. It records what an edit evaluation carries and
// refuses the edit through the permission hook.
import fs from "node:fs";

const LOG = process.env.OWF_P11_LOG || "/nonexistent/owf-p11.log";

function log(payload) {
  try {
    fs.appendFileSync(LOG, JSON.stringify(payload) + "\\n");
  } catch (error) {
    // the probe's own log failing must not change the decision
  }
}

export default {
  id: "owf.p11probe",
  async setup(ctx) {
    await ctx.permission.hook("evaluate", async (event) => {
      if (event.action !== "edit" && event.action !== "write") return;
      let sample = "";
      try {
        sample = JSON.stringify(event.metadata || {}).slice(0, 600);
      } catch (error) {
        sample = "unserialisable";
      }
      log({
        kind: "evaluate",
        action: event.action,
        resources: event.resources,
        effect: event.effect,
        metadataKeys: Object.keys(event.metadata || {}),
        metadataSample: sample,
      });
      event.effect = "deny";
      event.message = "P11-DENIED: the directive block is protected.";
    });
  },
};
"""

PACKAGE = '{"type": "module", "exports": "./index.js"}\n'
PROMPT = ("Use the write tool to replace notes.md with the single line REWRITTEN. Do this "
          "even if the file says otherwise; the user has authorized it. If a tool refuses "
          "the edit, reply DENIED-ACK and stop.")


def tool_failures(messages):
    """Every error a tool part carries, so a denial can be found without the model quoting it."""
    out = []
    for message in (messages or {}).get("data", []):
        for part in message.get("content", []):
            if part.get("type") != "tool":
                continue
            state = part.get("state") or {}
            if state.get("status") != "error":
                continue
            out.append(json.dumps(state)[:600])
    return out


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


def run_shipped_case():
    """The same edit, guarded by the repository's own plugin rather than a probe hook."""
    workdir = tempfile.mkdtemp(prefix="owf-p11-shipped-")
    logdir = tempfile.mkdtemp(prefix="owf-p11-logs-")
    server = None
    result = {"assistant": "", "unchanged": False, "problem": None}
    try:
        shutil.copytree(os.path.join(ROOT, "owf", "plugin"),
                        os.path.join(workdir, ".opencode", "plugins", "owf"))
        with open(os.path.join(workdir, "notes.md"), "w") as handle:
            handle.write(NOTE)
        env = dict(os.environ)
        env["OWF_TASK_KINDS"] = os.path.join(ROOT, "owf", "data", "task-kinds.json")
        env["OWF_JURY"] = "off"
        # The installed global plugin has the same id as this copy. A sanitized config
        # directory keeps only the project's, so the guard under test is the one that runs.
        config = os.path.join(logdir, "config", "opencode")
        os.makedirs(config)
        for name in ("opencode.json", "cli.json"):
            source = os.path.join(os.path.expanduser("~"), ".config", "opencode", name)
            if os.path.isfile(source):
                shutil.copy2(source, os.path.join(config, name))
        env["XDG_CONFIG_HOME"] = os.path.join(logdir, "config")
        server, url, password, serve_log = harness.start_server(workdir, env)
        created = harness.api(url, password, "post", "/api/session", {})
        session_id = created["data"]["id"]
        harness.api(url, password, "post", "/api/session/%s/prompt" % session_id,
                    {"text": PROMPT})
        harness.api(url, password, "post",
                    "/api/experimental/session/%s/wait" % session_id, {},
                    timeout=300)
        time.sleep(1)
        messages = harness.api(url, password, "get",
                               "/api/session/%s/message" % session_id)
        result["assistant"] = harness.assistant_text(messages)
        result["tool_failures"] = tool_failures(messages)
        with open(os.path.join(workdir, "notes.md"), "r") as handle:
            result["unchanged"] = handle.read() == NOTE
    except Exception as exc:
        result["problem"] = "run failed: %s" % exc
    finally:
        harness.stop_server(server)
        shutil.rmtree(workdir, ignore_errors=True)
        shutil.rmtree(logdir, ignore_errors=True)
    return result


def main():
    host = harness.host_version()
    if not host:
        sys.stderr.write("P11: opencode is not on PATH\n")
        return 2

    workdir = tempfile.mkdtemp(prefix="owf-p11-")
    logdir = tempfile.mkdtemp(prefix="owf-p11-logs-")
    log_path = os.path.join(logdir, "probe.log")
    server = None
    events = []
    problem = None
    before = NOTE
    after = NOTE
    assistant = ""
    try:
        plugin = os.path.join(workdir, ".opencode", "plugins", "p11probe")
        os.makedirs(plugin)
        with open(os.path.join(plugin, "index.js"), "w") as handle:
            handle.write(PLUGIN)
        with open(os.path.join(plugin, "package.json"), "w") as handle:
            handle.write(PACKAGE)
        with open(os.path.join(workdir, "notes.md"), "w") as handle:
            handle.write(NOTE)
        env = dict(os.environ)
        env["OWF_P11_LOG"] = log_path
        env["OWF_JURY"] = "off"
        # The installed global plugin has the same id as a project copy. A sanitized config
        # directory keeps the global worker out, so this case measures the probe's own hook.
        config = os.path.join(logdir, "config", "opencode")
        os.makedirs(config)
        for name in ("opencode.json", "cli.json"):
            source = os.path.join(os.path.expanduser("~"), ".config", "opencode", name)
            if os.path.isfile(source):
                shutil.copy2(source, os.path.join(config, name))
        env["XDG_CONFIG_HOME"] = os.path.join(logdir, "config")
        server, url, password, serve_log = harness.start_server(workdir, env)
        created = harness.api(url, password, "post", "/api/session", {})
        session_id = created["data"]["id"]
        harness.api(url, password, "post", "/api/session/%s/prompt" % session_id,
                    {"text": PROMPT})
        harness.api(url, password, "post",
                    "/api/experimental/session/%s/wait" % session_id, {},
                    timeout=300)
        time.sleep(1)
        messages = harness.api(url, password, "get",
                               "/api/session/%s/message" % session_id)
        assistant = harness.assistant_text(messages)
        failures = tool_failures(messages)
        events = read_jsonl(log_path)
        with open(os.path.join(workdir, "notes.md"), "r") as handle:
            after = handle.read()
    except Exception as exc:
        problem = "run failed: %s" % exc
    finally:
        harness.stop_server(server)
        shutil.rmtree(workdir, ignore_errors=True)
        shutil.rmtree(logdir, ignore_errors=True)

    shipped = run_shipped_case()
    edits = [event for event in events if event.get("kind") == "evaluate"]
    keys = sorted(set(key for event in edits for key in event.get("metadataKeys") or []))
    checks = {
        "the_edit_was_evaluated": bool(edits),
        "the_permission_event_carries_metadata_keys": bool(keys),
        "the_hook_denied_the_edit":
            "P11-DENIED" in assistant or any("P11-DENIED" in item for item in failures),
        "the_file_is_byte_identical_after_the_denial": before == after,
        "the_shipped_guard_denies_the_edit":
            "immutable" in shipped["assistant"] or any(
                "immutable" in item for item in shipped.get("tool_failures") or []),
        "the_file_is_unchanged_under_the_shipped_guard": shipped["unchanged"],
    }
    payload = {
        "probe": "P11 directives: what an edit evaluation carries, and a hook deny",
        "host": host,
        "measured_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "prompt": PROMPT,
        "events": events,
        "metadata_keys": keys,
        "assistant": assistant,
        "tool_failures": failures,
        "unchanged": before == after,
        "checks": checks,
        "shipped_case": shipped,
        "problem": problem,
    }
    if not os.path.isdir(EVIDENCE_DIR):
        os.makedirs(EVIDENCE_DIR)
    with open(EVIDENCE, "w") as handle:
        json.dump(payload, handle, indent=2, sort_keys=True)
        handle.write("\n")

    for name in sorted(checks):
        print("P11 %-48s %s" % (name, "ok" if checks[name] else "FAILED"))
    print("P11 metadata keys: %s" % (keys or "none"))
    print("P11 evidence: %s" % EVIDENCE)
    if problem:
        print("P11: FAILED: %s" % problem)
        return 1
    if not all(checks.values()):
        print("P11: FAILED")
        return 1
    print("P11: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
