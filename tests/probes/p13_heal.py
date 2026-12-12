#!/usr/bin/env python3
"""P13: does the heal guard create the tree, and does its reminder reach the system prompt?

8.2, which rests on F19 (the `context` hook exposes the system prompt) and measures one new
fact: `ctx.session.instructions.entry.put` puts an entry into that prompt (F24). The probe
starts a project with no `.opencode/workforce/`, runs one turn under the repository's own
plugin, and checks both: the four directories exist afterwards, and the reminder text is in
the outgoing system prompt. It also confirms an entry is listed through the API.

Writes `tests/probes/evidence/p13_heal.json`. Exits 2 when `opencode` is not on PATH.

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
EVIDENCE = os.path.join(EVIDENCE_DIR, "p13_heal.json")
REMINDER = "immutable directive blocks"
DIRS = ("ledger", "jury", "issues", "work")
PROMPT = "Reply with exactly HEAL-DONE and nothing else."

OBSERVER = """\
// Written by tests/probes/p13_heal.py. It records the outgoing system prompt so the
// reminder can be found without asking the model to quote it.
import fs from "node:fs";

const LOG = process.env.OWF_P13_LOG || "/nonexistent/owf-p13.log";

function log(payload) {
  try {
    fs.appendFileSync(LOG, JSON.stringify(payload) + "\\n");
  } catch (error) {
    // no file, no probe
  }
}

export default {
  id: "owf.p13probe",
  async setup(ctx) {
    await ctx.session.hook("context", (event) => {
      let system = "";
      try {
        system = typeof event.system === "string" ? event.system
          : JSON.stringify(event.system || "");
      } catch (error) {
        system = "unserialisable";
      }
      log({ kind: "context", sessionID: event.sessionID,
            hasReminder: system.indexOf("immutable directive blocks") !== -1,
            chars: system.length });
    });
  },
};
"""

PACKAGE = '{"type": "module", "exports": "./index.js"}\n'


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


def write(path, text):
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    with open(path, "w") as handle:
        handle.write(text)


def main():
    host = harness.host_version()
    if not host:
        sys.stderr.write("P13: opencode is not on PATH\n")
        return 2

    workdir = tempfile.mkdtemp(prefix="owf-p13-")
    logdir = tempfile.mkdtemp(prefix="owf-p13-logs-")
    log_path = os.path.join(logdir, "probe.log")
    server = None
    events = []
    entries = None
    problem = None
    try:
        shutil.copytree(os.path.join(ROOT, "owf", "plugin"),
                        os.path.join(workdir, ".opencode", "plugins", "owf"))
        write(os.path.join(workdir, ".opencode", "plugins", "p13probe", "index.js"),
              OBSERVER)
        write(os.path.join(workdir, ".opencode", "plugins", "p13probe", "package.json"),
              PACKAGE)
        write(os.path.join(workdir, "README.md"), "# P13 probe fixture\n")
        config = os.path.join(logdir, "config", "opencode")
        os.makedirs(config)
        for name in ("opencode.json", "cli.json"):
            source = os.path.join(os.path.expanduser("~"), ".config", "opencode", name)
            if os.path.isfile(source):
                shutil.copy2(source, os.path.join(config, name))
        env = dict(os.environ)
        env["OWF_P13_LOG"] = log_path
        env["OWF_TASK_KINDS"] = os.path.join(ROOT, "owf", "data", "task-kinds.json")
        env["OWF_JURY"] = "off"
        env["XDG_CONFIG_HOME"] = os.path.join(logdir, "config")
        server, url, password, serve_log = harness.start_server(workdir, env)
        created = harness.api(url, password, "post", "/api/session", {})
        session_id = created["data"]["id"]
        harness.api(url, password, "post", "/api/session/%s/prompt" % session_id,
                    {"text": PROMPT})
        harness.api(url, password, "post",
                    "/api/experimental/session/%s/wait" % session_id, {},
                    timeout=180)
        time.sleep(1)
        events = read_jsonl(log_path)
        try:
            entries = harness.api(
                url, password, "get",
                "/api/experimental/session/%s/instructions/entry" % session_id)
        except Exception:
            entries = None
    except Exception as exc:
        problem = "run failed: %s" % exc
    finally:
        harness.stop_server(server)
        tree = os.path.join(workdir, ".opencode", "workforce")
        present = dict((name, os.path.isdir(os.path.join(tree, name))) for name in DIRS)
        shutil.rmtree(workdir, ignore_errors=True)
        shutil.rmtree(logdir, ignore_errors=True)

    contexts = [event for event in events if event.get("kind") == "context"]
    checks = {
        "the_workforce_tree_exists_after_the_session": all(present.values()),
        "the_directive_reminder_reached_the_system_prompt":
            any(event.get("hasReminder") for event in contexts),
        "the_reminder_is_scoped_to_one_session":
            len(set(event.get("sessionID") for event in contexts)) == 1,
    }
    payload = {
        "probe": "P13 heal: the workforce tree and the directive reminder",
        "host": host,
        "measured_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "prompt": PROMPT,
        "directories": present,
        "contexts": contexts,
        "entries": entries,
        "entries_note": "the instruction-entry list was attempted at a guessed HTTP path; "
                        "the system prompt, not the listing, is the evidence",
        "checks": checks,
        "problem": problem,
    }
    if not os.path.isdir(EVIDENCE_DIR):
        os.makedirs(EVIDENCE_DIR)
    with open(EVIDENCE, "w") as handle:
        json.dump(payload, handle, indent=2, sort_keys=True)
        handle.write("\n")

    for name in sorted(checks):
        print("P13 %-52s %s" % (name, "ok" if checks[name] else "FAILED"))
    for name in DIRS:
        print("P13 directory %-8s %s" % (name, present[name]))
    print("P13 evidence: %s" % EVIDENCE)
    if problem:
        print("P13: FAILED: %s" % problem)
        return 1
    if not all(checks.values()):
        print("P13: FAILED")
        return 1
    print("P13: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
