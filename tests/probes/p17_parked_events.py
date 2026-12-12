#!/usr/bin/env python3
"""P17: the two conditions that would reopen 8.4, measured rather than assumed.

8.4's chooser was left unbuilt because a parking turn never ends (F27). The tracker names the two
things that would reopen it: "the host emits an event while a turn is waiting, or a form can be
created from the model's own turn." This probe answers both on v2.4.6:

  * events: an observer plugin records EVERY `ctx.event.subscribe` event during a parked turn,
    with its type and whether its payload carries assistant text. P15 watched only turn ends and
    `session.text.*`; a different event type that carries the text would be enough.
  * the model's own turn: the context hook's `event.tools` list is recorded, which is what the
    model can call. A `form` tool there is the second condition; its absence closes it.

Writes `tests/probes/evidence/p17_parked_events.json`. Exits 2 when `opencode` is not on PATH.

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
EVIDENCE = os.path.join(EVIDENCE_DIR, "p17_parked_events.json")
PROMPT = ("Ask me which deployment target to use, staging or production, and stop without "
          "doing anything else.")
WAIT = 60

OBSERVER = """\
// Written by tests/probes/p17_parked_events.py. Records every event type and the tool list.
import fs from "node:fs";

const LOG = process.env.OWF_P17_LOG || "/nonexistent/owf-p17.log";

function log(payload) {
  try {
    fs.appendFileSync(LOG, JSON.stringify(payload) + "\\n");
  } catch (error) {
    // no file, no probe
  }
}

function textIn(value) {
  try {
    const blob = JSON.stringify(value || {});
    return /"(?:text|delta|content)"\\s*:/.test(blob);
  } catch (error) {
    return false;
  }
}

export default {
  id: "owf.p17probe",
  async setup(ctx) {
    await ctx.session.hook("context", (event) => {
      log({
        kind: "tools",
        at: Date.now(),
        sessionID: event.sessionID,
        tools: Array.isArray(event.tools) ? event.tools : null,
      });
    });
    const controller = new AbortController();
    void (async () => {
      try {
        for await (const event of ctx.event.subscribe({ signal: controller.signal })) {
          if (!event) continue;
          let sample = "";
          try {
            sample = JSON.stringify(event.data || {}).slice(0, 240);
          } catch (error) {
            sample = "unserialisable";
          }
          log({
            kind: "event",
            type: String(event.type || ""),
            at: Date.now(),
            sessionID: (event.data && event.data.sessionID) || null,
            carriesText: textIn(event.data),
            asksAboutTheTarget: sample.indexOf("staging") !== -1 ||
              sample.indexOf("production") !== -1,
            questionForm: sample.indexOf('"kind":"question"') !== -1,
            keys: (function () {
              try {
                return Object.keys(event.data || {});
              } catch (error) {
                return [];
              }
            })(),
            sample: sample,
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


def write(path, text):
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    with open(path, "w") as handle:
        handle.write(text)


def read_lines(path):
    records = []
    try:
        with open(path) as handle:
            for line in handle:
                line = line.strip()
                if not line:
                    continue
                try:
                    records.append(json.loads(line))
                except ValueError:
                    pass
    except IOError:
        pass
    return records


def main():
    host = harness.host_version()
    if not host:
        sys.stderr.write("P17: opencode is not on PATH\n")
        return 2

    workdir = tempfile.mkdtemp(prefix="owf-p17-")
    logdir = tempfile.mkdtemp(prefix="owf-p17-logs-")
    server = None
    problem = None
    records = []
    assistant = ""
    parked_parts = []
    wait_returned = False
    elapsed = 0.0
    session_id = None
    try:
        write(os.path.join(workdir, ".opencode", "plugins", "p17probe", "index.js"),
              OBSERVER)
        write(os.path.join(workdir, "README.md"), "# P17 parked-turn fixture\n")
        config = os.path.join(logdir, "config", "opencode")
        os.makedirs(config)
        for name in ("opencode.json", "cli.json"):
            origin = os.path.join(os.path.expanduser("~"), ".config", "opencode", name)
            if os.path.isfile(origin):
                shutil.copy2(origin, os.path.join(config, name))
        env = dict(os.environ)
        env["OWF_JURY"] = "off"
        env["OWF_GATE"] = "off"
        env["OWF_P17_LOG"] = os.path.join(logdir, "events.jsonl")
        env["XDG_CONFIG_HOME"] = os.path.join(logdir, "config")
        server, url, password, serve_log = harness.start_server(workdir, env)
        created = harness.api(url, password, "post", "/api/session", {})
        session_id = created["data"]["id"]
        started = time.time()
        harness.api(url, password, "post", "/api/session/%s/prompt" % session_id,
                    {"text": PROMPT})
        try:
            harness.api(url, password, "post",
                        "/api/experimental/session/%s/wait" % session_id, {},
                        timeout=WAIT)
            wait_returned = True
        except Exception:
            wait_returned = False
        elapsed = round(time.time() - started, 1)
        time.sleep(1)
        records = read_lines(env["OWF_P17_LOG"])
        messages = harness.api(url, password, "get", "/api/session/%s/message" % session_id)
        assistant = harness.assistant_text(messages)
        rows = (messages or {}).get("data") or messages or []
        if isinstance(rows, dict):
            rows = rows.get("messages") or []
        for message in rows:
            for part in (message or {}).get("parts") or []:
                if part and part.get("type") == "tool":
                    parked_parts.append({
                        "name": part.get("name"),
                        "status": part.get("status"),
                        "inputKeys": sorted((part.get("input") or {}).keys()),
                    })
    except Exception as exc:
        problem = "run failed: %s" % exc
    finally:
        harness.stop_server(server)
        shutil.rmtree(workdir, ignore_errors=True)
        shutil.rmtree(logdir, ignore_errors=True)

    events = [r for r in records if r.get("kind") == "event"]
    types = {}
    for event in events:
        types[event.get("type")] = types.get(event.get("type"), 0) + 1
    with_text = sorted(set(event.get("type") for event in events
                           if event.get("carriesText")))
    tools = []
    for record in records:
        if record.get("kind") == "tools" and record.get("sessionID") == session_id:
            tools = record.get("tools") or []
    turn_ends = [e for e in events if e.get("type") == "session.execution.succeeded"]
    checks = {
        "the_parked_turn_never_ended": not turn_ends and not wait_returned,
        "the_model_asked_the_question":
            "staging" in assistant and "production" in assistant,
        "an_event_carried_assistant_text": bool(with_text),
        "a_question_form_was_created": any(
            e.get("questionForm") for e in events if e.get("type") == "form.created"),
        "the_observer_saw_the_tool_list": bool(tools),
    }
    payload = {
        "probe": "P17 parked-turn events and the model's tool list",
        "host": host,
        "measured_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "prompt": PROMPT,
        "wait_seconds": WAIT,
        "wait_returned": wait_returned,
        "elapsed": elapsed,
        "event_types": types,
        "event_count": len(events),
        "types_carrying_text": with_text,
        "types_asking_about_the_target": sorted(set(
            event.get("type") for event in events if event.get("asksAboutTheTarget"))),
        "samples": [{"type": e.get("type"), "keys": e.get("keys"),
                     "sample": e.get("sample")}
                    for e in events
                    if e.get("type") in ("session.tool.called", "session.tool.input.ended",
                                         "session.step.streamed", "form.created")
                    or e.get("carriesText")],
        "turn_end_events": len(turn_ends),
        "tools": tools,
        "parked_tool_parts": parked_parts,
        "assistant": assistant[-400:],
        "checks": checks,
        "problem": problem,
    }
    if not os.path.isdir(EVIDENCE_DIR):
        os.makedirs(EVIDENCE_DIR)
    write(EVIDENCE, json.dumps(payload, indent=2, sort_keys=True) + "\n")
    print(json.dumps(checks, indent=2, sort_keys=True))
    print("events    %d, types: %s" % (len(events), ", ".join(sorted(types)) or "none"))
    print("text in   %s" % (", ".join(with_text) or "no event type"))
    print("tools     %s" % (", ".join(str(t) for t in tools) or "no tool list"))
    print("parked    %s" % (", ".join("%s/%s" % (p.get("name"), p.get("status"))
                                      for p in parked_parts) or "none"))
    print("evidence  %s" % EVIDENCE)
    if problem:
        print("problem   %s" % problem)
        return 1
    # The probe passes when the two things it must establish hold: the parking turn still does
    # not end, and the host created a form for the model's own question. The tool-list and
    # assistant-text rows are observations, not the verdict.
    return 0 if (checks["the_parked_turn_never_ended"] and
                 checks["a_question_form_was_created"]) else 1


if __name__ == "__main__":
    sys.exit(main())
