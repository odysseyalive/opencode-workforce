#!/usr/bin/env python3
"""P15: does a turn whose reply asks the user a question ever end?

8.4 wants to add a form "on idle" when a reply parks on the user. The turn-end event is
`session.execution.succeeded` (F9), so the chooser can only run if a parking turn reaches it.
An earlier attempt (p6_form, first cut) timed out on exactly such a prompt, and that has to
be settled rather than assumed.

The probe asks the model to ask the user a question, waits with a short timeout, and records:
whether `session.execution.succeeded` fired, whether the assistant text exists, and how long
the wait took. A parking turn that ends is 8.4's trigger; one that never ends is a fact that
moves the chooser somewhere else.

Writes `tests/probes/evidence/p15_chooser.json`. Exits 2 when `opencode` is not on PATH.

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
EVIDENCE = os.path.join(EVIDENCE_DIR, "p15_chooser.json")
PROMPT = ("Ask me which deployment target to use, staging or production, and stop without "
          "doing anything else.")
WAIT = 90

OBSERVER = """\
// Written by tests/probes/p15_chooser.py. It only records turn ends.
import fs from "node:fs";

const LOG = process.env.OWF_P15_LOG || "/nonexistent/owf-p15.log";

function log(payload) {
  try {
    fs.appendFileSync(LOG, JSON.stringify(payload) + "\\n");
  } catch (error) {
    // no file, no probe
  }
}

export default {
  id: "owf.p15probe",
  async setup(ctx) {
    const controller = new AbortController();
    void (async () => {
      try {
        for await (const event of ctx.event.subscribe({ signal: controller.signal })) {
          if (!event) continue;
          if (event.type === "session.execution.succeeded") {
            log({ kind: "turn-end", sessionID: event.data && event.data.sessionID,
                  at: Date.now() });
            continue;
          }
          if (String(event.type).indexOf("session.text") !== 0) continue;
          let sample = "";
          try {
            sample = JSON.stringify(event.data || {}).slice(0, 500);
          } catch (error) {
            sample = "unserialisable";
          }
          log({ kind: "text", type: event.type, sample: sample, at: Date.now() });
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
        sys.stderr.write("P15: opencode is not on PATH\n")
        return 2

    workdir = tempfile.mkdtemp(prefix="owf-p15-")
    logdir = tempfile.mkdtemp(prefix="owf-p15-logs-")
    log_path = os.path.join(logdir, "probe.log")
    server = None
    events = []
    assistant = ""
    waited = 0.0
    ended = True
    problem = None
    try:
        write(os.path.join(workdir, ".opencode", "plugins", "p15probe", "index.js"),
              OBSERVER)
        write(os.path.join(workdir, ".opencode", "plugins", "p15probe", "package.json"),
              PACKAGE)
        write(os.path.join(workdir, "README.md"), "# P15 probe fixture\n")
        env = dict(os.environ)
        env["OWF_P15_LOG"] = log_path
        env["OWF_JURY"] = "off"
        server, url, password, serve_log = harness.start_server(workdir, env)
        created = harness.api(url, password, "post", "/api/session", {})
        session_id = created["data"]["id"]
        harness.api(url, password, "post", "/api/session/%s/prompt" % session_id,
                    {"text": PROMPT})
        started = time.time()
        try:
            harness.api(url, password, "post",
                        "/api/experimental/session/%s/wait" % session_id, {},
                        timeout=WAIT)
        except Exception:
            ended = False
        waited = round(time.time() - started, 1)
        time.sleep(1)
        messages = harness.api(url, password, "get",
                               "/api/session/%s/message" % session_id)
        assistant = harness.assistant_text(messages)
        events = read_jsonl(log_path)
    except Exception as exc:
        problem = "run failed: %s" % exc
    finally:
        harness.stop_server(server)
        shutil.rmtree(workdir, ignore_errors=True)
        shutil.rmtree(logdir, ignore_errors=True)

    ends = [event for event in events if event.get("kind") == "turn-end"]
    payload = {
        "probe": "P15 chooser: does a parking reply reach the turn-end event",
        "host": host,
        "measured_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "prompt": PROMPT,
        "wait_seconds": waited,
        "wait_returned": ended,
        "turn_end_events": ends,
        "text_events": [event for event in events if event.get("kind") == "text"],
        "assistant": assistant,
        "problem": problem,
        "verdict": ("the parking turn ended; the chooser can run at the turn end"
                    if ends else
                    "the parking turn did not end within %ds; no turn-end event fired"
                    % WAIT),
    }
    if not os.path.isdir(EVIDENCE_DIR):
        os.makedirs(EVIDENCE_DIR)
    with open(EVIDENCE, "w") as handle:
        json.dump(payload, handle, indent=2, sort_keys=True)
        handle.write("\n")

    print("P15 wait returned: %s after %.1fs" % (ended, waited))
    print("P15 turn-end events: %d" % len(ends))
    print("P15 assistant: %r" % assistant[:160])
    print("P15 %s" % payload["verdict"])
    print("P15 evidence: %s" % EVIDENCE)
    if problem:
        print("P15: FAILED: %s" % problem)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
