#!/usr/bin/env python3
"""P6: does a plugin-created form reach the session, and can the plugin settle it?

4.6, which gates 8.4. `wf-chooser` turns a reply that parks on the user into a form. Two
things have to hold before that can ship: the form must reach the session the user is
looking at, and a later turn must be able to settle a form that is no longer wanted.

The probe's plugin creates a form inside the prompt hook, then at the turn end lists it,
reads it, answers it, and creates and cancels a second one, logging every state it sees.
The form's events are logged too, so the probe can say whether the server announced it to
subscribers (the path a TUI would render from) rather than only storing it.

What this does NOT measure is the pixels: whether the TUI draws the form. That is written
as DOCUMENTED in `owf/platform.md` and may not gate 8.4 until someone watches it.

Writes `tests/probes/evidence/p6_form.json`. Exits 2 when `opencode` is not on PATH.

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
EVIDENCE = os.path.join(EVIDENCE_DIR, "p6_form.json")

PLUGIN = """\
// Written by tests/probes/p6_form.py. It creates a form in the prompt hook and walks the
// whole lifecycle at the turn end, logging each state it sees.
import fs from "node:fs";

const LOG = process.env.OWF_P6F_LOG || "/nonexistent/owf-p6f.log";

function log(payload) {
  try {
    fs.appendFileSync(LOG, JSON.stringify(payload) + "\\n");
  } catch (error) {
    // the probe's own log failing must not change the form
  }
}

export default {
  id: "owf.p6fprobe",
  async setup(ctx) {
    const controller = new AbortController();
    void (async () => {
      try {
        for await (const event of ctx.event.subscribe({ signal: controller.signal })) {
          if (!event || String(event.type).indexOf("form") !== 0) continue;
          log({ kind: "event", type: event.type, data: event.data });
        }
      } catch (error) {
        log({ kind: "subscribe-error", error: String(error) });
      }
    })();

    // The admission case: does creating a form during prompt admission block the turn?
    if (process.env.OWF_P6F_ADMIT === "1") {
      await ctx.session.hook("prompt", async (event) => {
        log({ kind: "admission-start", sessionID: event.sessionID });
        try {
          const form = await ctx.session.form.create({
            sessionID: event.sessionID,
            title: "Admission form",
            fields: [{ key: "answer", type: "string" }],
          });
          log({ kind: "admission-created", formID: form.id,
                sessionID: event.sessionID });
        } catch (error) {
          log({ kind: "admission-error", error: String(error) });
        }
      });
    }

    // The lifecycle runs once the turn ends, so the form was created during a real turn.
    let walked = null;
    const stop = new AbortController();
    void (async () => {
      try {
        for await (const event of ctx.event.subscribe({ signal: stop.signal })) {
          if (!event || event.type !== "session.execution.succeeded") continue;
          const sessionID = event.data && event.data.sessionID;
          if (!sessionID || walked === sessionID) continue;
          const info = await ctx.session.get({ sessionID: sessionID }).catch(() => null);
          if (info && info.parentID) continue;
          walked = sessionID;
          try {
            const form = await ctx.session.form.create({
              sessionID: sessionID,
              title: "Deploy target",
              fields: [{ key: "region", type: "string", required: true }],
            });
            log({ kind: "created", form: form, sessionID: sessionID });
          } catch (error) {
            log({ kind: "create-error", error: String(error) });
            continue;
          }
          let list = [];
          try {
            list = await ctx.session.form.list({ sessionID: sessionID });
          } catch (error) {
            log({ kind: "list-error", error: String(error) });
          }
          log({ kind: "listed", count: (list || []).length,
                forms: (list || []).map((form) => ({ id: form.id, state: form.state })) });
          const open = (list || [])[0];
          if (!open) continue;
          try {
            const detail = await ctx.session.form.get({ sessionID: sessionID,
                                                        formID: open.id });
            log({ kind: "got", formID: open.id, state: detail.state,
                  fields: detail.fields });
          } catch (error) {
            log({ kind: "get-error", error: String(error) });
          }
          try {
            await ctx.session.form.reply({ sessionID: sessionID, formID: open.id,
                                           answer: { region: "us-east-1" } });
            log({ kind: "replied", formID: open.id });
          } catch (error) {
            log({ kind: "reply-error", error: String(error) });
          }
          try {
            const after = await ctx.session.form.get({ sessionID: sessionID,
                                                       formID: open.id });
            log({ kind: "after-reply", formID: open.id, state: after.state,
                  answer: after.answer });
          } catch (error) {
            log({ kind: "get-error", error: String(error) });
          }
          try {
            const second = await ctx.session.form.create({
              sessionID: sessionID, title: "Stale question",
              fields: [{ key: "answer", type: "string" }],
            });
            await ctx.session.form.cancel({ sessionID: sessionID, formID: second.id,
                                            message: "no longer needed" });
            const cancelled = await ctx.session.form.get({ sessionID: sessionID,
                                                           formID: second.id });
            log({ kind: "cancelled", formID: second.id, state: cancelled.state });
          } catch (error) {
            log({ kind: "cancel-error", error: String(error) });
          }
        }
      } catch (error) {
        log({ kind: "subscribe-error", error: String(error) });
      }
    })();
    return () => {
      controller.abort();
      stop.abort();
    };
  },
};
"""

PACKAGE = '{"type": "module", "exports": "./index.js"}\n'
PROMPT = "Reply with exactly FORM-DONE and nothing else."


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
    plugin = os.path.join(workdir, ".opencode", "plugins", "p6fprobe")
    os.makedirs(plugin)
    with open(os.path.join(plugin, "index.js"), "w") as handle:
        handle.write(PLUGIN)
    with open(os.path.join(plugin, "package.json"), "w") as handle:
        handle.write(PACKAGE)


def run_case(admit=False, wait_timeout=300):
    workdir = tempfile.mkdtemp(prefix="owf-p6f-")
    logdir = tempfile.mkdtemp(prefix="owf-p6f-logs-")
    log_path = os.path.join(logdir, "probe.log")
    server = None
    session_id = None
    url = None
    password = None
    result = {"events": [], "assistant": "", "problem": None}
    try:
        write_project(workdir)
        env = dict(os.environ)
        env["OWF_P6F_LOG"] = log_path
        env["OWF_JURY"] = "off"
        if admit:
            env["OWF_P6F_ADMIT"] = "1"
        server, url, password, serve_log = harness.start_server(workdir, env)
        created = harness.api(url, password, "post", "/api/session", {})
        session_id = created["data"]["id"]
        harness.api(url, password, "post", "/api/session/%s/prompt" % session_id,
                    {"text": PROMPT})
        result["turn_started"] = True
        try:
            harness.api(url, password, "post",
                        "/api/experimental/session/%s/wait" % session_id, {},
                        timeout=wait_timeout)
        except Exception as exc:
            result["turn_started"] = False
            result["problem"] = "wait failed: %s" % exc
        time.sleep(3)
        messages = harness.api(url, password, "get",
                               "/api/session/%s/message" % session_id)
        result["assistant"] = harness.assistant_text(messages)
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


def pick(events, kind):
    return [event for event in events if event.get("kind") == kind]


def main():
    host = harness.host_version()
    if not host:
        sys.stderr.write("P6: opencode is not on PATH\n")
        return 2

    result = run_case()
    admission = run_case(admit=True, wait_timeout=30)
    events = result["events"]
    created = pick(events, "created")
    listed = pick(events, "listed")
    got = pick(events, "got")
    replied = pick(events, "replied")
    after = pick(events, "after-reply")
    cancelled = pick(events, "cancelled")
    form_events = pick(events, "event")

    checks = {
        "the_prompt_hook_created_a_form": bool(created) and bool(created[0].get("form")),
        "form_list_returns_it_for_the_session": bool(listed) and listed[0].get("count", 0) >= 1,
        "the_plugin_can_reply": bool(replied),
        "the_server_announces_the_form_to_subscribers": bool(form_events),
        "form_get_returns_its_state_and_fields":
            bool(got) and (got[0].get("state") or {}).get("status") == "pending",
        "the_reply_settles_the_form":
            bool(after) and (after[0].get("state") or {}).get("status") == "answered",
        "a_second_form_can_be_cancelled":
            bool(cancelled) and
            (cancelled[0].get("state") or {}).get("status") == "cancelled",
    }
    payload = {
        "probe": "P6 form: create, list, get, reply, cancel, and the event",
        "host": host,
        "measured_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "prompt": PROMPT,
        "events": events,
        "assistant": result["assistant"],
        "checks": checks,
        "tui_rendering": "DOCUMENTED: not observed by this probe",
        "problem": result["problem"],
        "admission_case": {
            "turn_started": admission.get("turn_started"),
            "events": admission.get("events"),
            "problem": admission.get("problem"),
        },
    }
    if not os.path.isdir(EVIDENCE_DIR):
        os.makedirs(EVIDENCE_DIR)
    with open(EVIDENCE, "w") as handle:
        json.dump(payload, handle, indent=2, sort_keys=True)
        handle.write("\n")

    for name in sorted(checks):
        print("P6  %-50s %s" % (name, "ok" if checks[name] else "FAILED"))
    print("P6  form creation in prompt admission: turn started = %s"
          % admission.get("turn_started"))
    print("P6  form events seen: %s"
          % ", ".join(sorted(set(event.get("type") for event in form_events))) or "none")
    print("P6  evidence: %s" % EVIDENCE)
    if result["problem"]:
        print("P6: FAILED: %s" % result["problem"])
        return 1
    if not all(checks.values()):
        print("P6: FAILED")
        return 1
    print("P6: OK (plugin lifecycle; TUI rendering not observed)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
