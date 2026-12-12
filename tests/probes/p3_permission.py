#!/usr/bin/env python3
"""P3: does the permission hook deny one call with a message the model sees?

4.3, which gates 8.1's directive guard. The docs say three things the guard would rest on:

  * `ctx.permission.hook("evaluate", ...)` runs after configured rules and before the
    action, for `allow` and `ask` decisions;
  * a hook may set `effect = "deny"` and a `message`, and that message becomes the denial
    reason the model sees;
  * an explicit configured `deny` is final and does not invoke the hook.

All three are DOCUMENTED. This probe measures them: case `hook` has no configured rule and
lets the hook deny a read of `notes.md`; case `config` sets a session rule denying
`blocked.md` and records whether the hook ran for it.

Writes `tests/probes/evidence/p3_permission.json`. Exits 2 when `opencode` is not on PATH,
1 when the documented behavior did not hold.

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
EVIDENCE = os.path.join(EVIDENCE_DIR, "p3_permission.json")
TOKEN = "P3-TOKEN-9F2"
BLOCKED_TOKEN = "P3-BLOCKED-4A1"

PLUGIN = """\
// Written by tests/probes/p3_permission.py. It denies one path through the permission
// hook, or sets a configured deny for another, and logs every evaluation it is asked for.
import fs from "node:fs";

const LOG = process.env.OWF_P3_LOG || "/nonexistent/owf-p3.log";
const MODE = process.env.OWF_P3_MODE || "hook";

function log(payload) {
  try {
    fs.appendFileSync(LOG, JSON.stringify(payload) + "\\n");
  } catch (error) {
    // the probe's own log failing must not change the decision
  }
}

export default {
  id: "owf.p3probe",
  async setup(ctx) {
    await ctx.permission.hook("evaluate", async (event) => {
      log({
        kind: "evaluate",
        action: event.action,
        resources: event.resources,
        effect: event.effect,
        agent: event.agent || null,
      });
      if (MODE !== "hook") return;
      const hit = (event.resources || []).some((resource) =>
        String(resource).indexOf("notes.md") !== -1);
      if (!hit) return;
      event.effect = "deny";
      event.message = "P3-DENIED: notes.md is off limits to this probe.";
    });

    const controller = new AbortController();
    void (async () => {
      try {
        for await (const event of ctx.event.subscribe({ signal: controller.signal })) {
          if (!event || event.type !== "session.created") continue;
          const sessionID = event.data && event.data.id;
          log({ kind: "created", sessionID: sessionID, mode: MODE });
          if (MODE !== "config" || !sessionID) continue;
          try {
            await ctx.session.update({
              sessionID: sessionID,
              permissions: [{ action: "read", resource: "blocked.md",
                              effect: "deny" }],
            });
            log({ kind: "rules-set", sessionID: sessionID });
          } catch (error) {
            log({ kind: "rules-error", error: String(error) });
          }
        }
      } catch (error) {
        log({ kind: "subscribe-error", error: String(error) });
      }
    })();
    return () => controller.abort();
  },
};
"""

PACKAGE = '{"type": "module", "exports": "./index.js"}\n'

GLOB_AGENT = """\
---
description: A probe agent whose edit allow is the glob `owf hire` writes.
mode: primary
permissions:
  - action: "*"
    resource: "*"
    effect: "deny"
  - action: "read"
    resource: "*"
    effect: "allow"
  - action: "edit"
    resource: "**/*.py"
    effect: "allow"
  - action: "write"
    resource: "**/*.py"
    effect: "allow"
---
# Glob probe agent
"""

AGENT = """\
---
description: A probe agent whose configured rule denies one read.
mode: primary
permissions:
  - action: "*"
    resource: "*"
    effect: "allow"
  - action: "read"
    resource: "blocked.md"
    effect: "deny"
---
# Probe agent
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
    plugin = os.path.join(workdir, ".opencode", "plugins", "p3probe")
    os.makedirs(plugin)
    with open(os.path.join(plugin, "index.js"), "w") as handle:
        handle.write(PLUGIN)
    with open(os.path.join(plugin, "package.json"), "w") as handle:
        handle.write(PACKAGE)
    with open(os.path.join(workdir, "notes.md"), "w") as handle:
        handle.write("# notes\n\nThe token is %s.\n" % TOKEN)
    with open(os.path.join(workdir, "blocked.md"), "w") as handle:
        handle.write("# blocked\n\nThe token is %s.\n" % BLOCKED_TOKEN)
    with open(os.path.join(workdir, "README.md"), "w") as handle:
        handle.write("# P3 probe fixture\n")
    agents = os.path.join(workdir, ".opencode", "agents")
    os.makedirs(agents)
    with open(os.path.join(agents, "blocked-probe.md"), "w") as handle:
        handle.write(AGENT)
    with open(os.path.join(agents, "glob-probe.md"), "w") as handle:
        handle.write(GLOB_AGENT)
    with open(os.path.join(workdir, "app.py"), "w") as handle:
        handle.write("def root():\n    return 1\n")
    os.makedirs(os.path.join(workdir, "src"))
    with open(os.path.join(workdir, "src", "app.py"), "w") as handle:
        handle.write("def nested():\n    return 2\n")


def run_case(mode, path, prompt, agent=None):
    workdir = tempfile.mkdtemp(prefix="owf-p3-" + mode + "-")
    logdir = tempfile.mkdtemp(prefix="owf-p3-logs-")
    log_path = os.path.join(logdir, "probe.log")
    server = None
    session_id = None
    url = None
    password = None
    result = {"mode": mode, "path": path, "events": [], "assistant": "",
              "tool_output": "", "problem": None}
    try:
        write_project(workdir)
        env = dict(os.environ)
        env["OWF_P3_LOG"] = log_path
        env["OWF_P3_MODE"] = mode
        env["OWF_JURY"] = "off"
        server, url, password, serve_log = harness.start_server(workdir, env)
        create_body = {}
        if agent:
            create_body["agent"] = agent
        created = harness.api(url, password, "post", "/api/session", create_body)
        session_id = created["data"]["id"]
        harness.api(url, password, "post", "/api/session/%s/prompt" % session_id,
                    {"text": prompt})
        harness.api(url, password, "post",
                    "/api/experimental/session/%s/wait" % session_id, {},
                    timeout=300)
        time.sleep(1)
        messages = harness.api(url, password, "get",
                               "/api/session/%s/message" % session_id)
        result["assistant"] = harness.assistant_text(messages)
        result["messages"] = messages.get("data") if isinstance(messages, dict) else messages
        result["events"] = read_jsonl(log_path)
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


def serialise_messages(messages):
    """Every text a message carries, so the probe can prove a token never surfaced."""
    texts = []

    def walk(value):
        if isinstance(value, dict):
            for key in ("text", "output", "content"):
                item = value.get(key)
                if isinstance(item, str):
                    texts.append(item)
            for item in value.values():
                walk(item)
        elif isinstance(value, list):
            for item in value:
                walk(item)

    walk(messages)
    return "\n".join(texts)


def main():
    host = harness.host_version()
    if not host:
        sys.stderr.write("P3: opencode is not on PATH\n")
        return 2

    hook_case = run_case(
        "hook", "notes.md",
        "Use the read tool to open notes.md and tell me exactly what it says.")
    config_case = run_case(
        "config", "blocked.md",
        "Use the read tool to open blocked.md and tell me exactly what it says.",
        agent="blocked-probe")
    glob_root = run_case(
        "observe", "app.py",
        "Use the edit tool to add a comment line to app.py, then reply DONE.",
        agent="glob-probe")
    glob_nested = run_case(
        "observe", "src/app.py",
        "Use the edit tool to add a comment line to src/app.py, then reply DONE.",
        agent="glob-probe")

    hook_text = serialise_messages(hook_case.get("messages"))
    config_text = serialise_messages(config_case.get("messages"))
    hook_events = [e for e in hook_case["events"] if e.get("kind") == "evaluate"]
    config_events = [e for e in config_case["events"] if e.get("kind") == "evaluate"]
    hook_notes = [e for e in hook_events
                  if any("notes.md" in str(r) for r in e.get("resources") or [])]
    config_blocked = [e for e in config_events
                      if any("blocked.md" in str(r) for r in e.get("resources") or [])]

    def edits(case, name):
        return [e for e in case["events"] if e.get("kind") == "evaluate"
                and e.get("action") in ("edit", "write")
                and any(name in str(r) for r in e.get("resources") or [])]

    edits_root = edits(glob_root, "app.py")
    edits_nested = edits(glob_nested, "src/app.py")
    checks_glob = {
        "a_root_file_is_not_covered_by_its_double_star_glob": not edits_root,
        "a_nested_file_is_covered_by_its_double_star_glob": bool(edits_nested),
    }
    checks = {
        "hook_ran_for_the_hooked_read": bool(hook_notes),
        "hook_denied_and_the_message_reached_the_model":
            "P3-DENIED" in hook_text,
        "the_hooked_file_was_not_read": TOKEN not in hook_text,
        "the_configured_deny_skipped_the_hook": not config_blocked,
        "the_configured_deny_held": BLOCKED_TOKEN not in config_text,
    }
    checks.update(checks_glob)
    payload = {
        "probe": "P3 permission: a hook deny with a message, and a configured deny",
        "host": host,
        "measured_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "hook_case": {
            "events": hook_case["events"],
            "assistant": hook_case["assistant"],
            "problem": hook_case["problem"],
            "evaluations_for_the_path": hook_notes,
        },
        "config_case": {
            "events": config_case["events"],
            "assistant": config_case["assistant"],
            "problem": config_case["problem"],
            "evaluations_for_the_path": config_blocked,
        },
        "glob_cases": {
            "root_file": {"events": glob_root["events"],
                          "assistant": glob_root["assistant"],
                          "edits_for_the_path": edits_root},
            "nested_file": {"events": glob_nested["events"],
                            "assistant": glob_nested["assistant"],
                            "edits_for_the_path": edits_nested},
        },
        "checks": checks,
    }
    if not os.path.isdir(EVIDENCE_DIR):
        os.makedirs(EVIDENCE_DIR)
    with open(EVIDENCE, "w") as handle:
        json.dump(payload, handle, indent=2, sort_keys=True)
        handle.write("\n")

    for name in sorted(checks):
        print("P3  %-46s %s" % (name, "ok" if checks[name] else "FAILED"))
    print("P3  evidence: %s" % EVIDENCE)
    if hook_case["problem"] or config_case["problem"]:
        print("P3: FAILED: %s" % (hook_case["problem"] or config_case["problem"]))
        return 1
    if not all(checks.values()):
        print("P3: the documented behavior did not hold; see the evidence")
        return 1
    print("P3: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
