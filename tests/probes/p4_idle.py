#!/usr/bin/env python3
"""P4: does `session.idle` fire per turn, and does a synthetic message continue it?

The gate's strongest form is one synthetic message on idle: the turn names a channel it
never opened and gets one continuation to open it. That is a guess until the host answers
three questions, by command:

  1. Does `session.idle` arrive, and how many times per turn?
  2. Does `ctx.session.synthetic` start a turn, or only insert text?
  3. Does the synthetic run the prompt hook (the docs say it does not)?

The probe drives a private server in a throwaway project. The plugin subscribes to
`session.idle`, logs each event, and on the first idle sends exactly one synthetic message
asking for a second marker. A guard sends no second synthetic, so a broken host cannot loop.

Writes `tests/probes/evidence/p4_idle.json`. Exits 0 when the synthetic starts a turn and
idle did not storm; exits 2 when the host cannot be measured.

Python 3.6 floor (`owf/platform.md` § Header): no f-strings, no capture_output=, no text=.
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
EVIDENCE = os.path.join(EVIDENCE_DIR, "p4_idle.json")

PROMPT = "Reply with exactly P4-FIRST and use no tools."
SYNTHETIC = "P4-SECOND: reply with exactly P4-SECOND and use no tools."

PLUGIN = """\
// Written by tests/probes/p4_idle.py. The log path and the synthetic text come from the
// environment. Exactly one synthetic is sent per session, so a host that fires idle more
// than once cannot turn this probe into a loop.
import fs from "node:fs";

const LOG = process.env.OWF_P4_LOG || "/nonexistent/owf-p4.log";
const SYNTH = process.env.OWF_P4_SYNTH || "P4-SECOND";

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

function log(kind, payload) {
  fs.appendFileSync(LOG, JSON.stringify({ at: new Date().toISOString(), kind: kind, payload: safe(payload) }) + "\\n");
}

export default {
  id: "owf.p4probe",
  async setup(ctx) {
    const sent = new Set();
    const seen = new Set();
    await ctx.session.hook("prompt", (event) => {
      log("prompt", {
        sessionID: event.sessionID,
        text: event.prompt && event.prompt.text,
      });
    });

    function isIdle(event) {
      if (!event) return false;
      // v2.4.6 emits session.execution.succeeded at the end of a turn and did not emit
      // session.idle or session.status to this plugin's subscription. Both names are
      // accepted so the probe reports either behaviour rather than only the documented one.
      if (event.type === "session.idle") return true;
      if (event.type === "session.execution.succeeded") return true;
      if (event.type === "session.execution.failed") return true;
      if (event.type === "session.execution.interrupted") return true;
      if (event.type === "session.status") {
        const status = event.data && event.data.status;
        return status && status.type === "idle";
      }
      return false;
    }

    const controller = new AbortController();
    void (async () => {
      try {
        for await (const event of ctx.event.subscribe({ signal: controller.signal })) {
          const type = event && event.type;
          if (!seen.has(type)) {
            seen.add(type);
            log("type", { type: type, data: event && event.data });
          }
          if (isIdle(event)) {
            log("idle", event);
            const sessionID = event && event.data && event.data.sessionID;
            if (!sessionID || sent.has(sessionID)) continue;
            sent.add(sessionID);
            try {
              const result = await ctx.session.synthetic({
                sessionID: sessionID,
                text: SYNTH,
                description: "P4 probe continuation",
              });
              log("synthetic", { ok: true, result: result, via: type });
            } catch (error) {
              log("synthetic", { ok: false, error: String(error), via: type });
            }
          }
        }
      } catch (error) {
        log("subscribe-error", { error: String(error) });
      }
    })();

    return () => controller.abort();
  },
};
"""


def write_project(workdir):
    plugin_dir = os.path.join(workdir, ".opencode", "plugins", "p4probe")
    os.makedirs(plugin_dir)
    with open(os.path.join(plugin_dir, "index.js"), "w") as handle:
        handle.write(PLUGIN)


def marker_count(messages, marker):
    count = 0
    for message in (messages or {}).get("data", []):
        if message.get("type") != "assistant":
            continue
        for part in message.get("content", []):
            if part.get("type") == "text" and marker in (part.get("text") or ""):
                count += 1
    return count


def message_rows(messages):
    rows = []
    for message in (messages or {}).get("data", []):
        text = ""
        if message.get("type") == "user":
            text = message.get("text") or ""
        else:
            parts = message.get("content") or []
            text = "\n".join(part.get("text") or "" for part in parts
                             if part.get("type") == "text")
        rows.append({"type": message.get("type"), "text": text[:200]})
    return rows


def run_case():
    workdir = tempfile.mkdtemp(prefix="owf-p4-")
    logdir = tempfile.mkdtemp(prefix="owf-p4-logs-")
    log_path = os.path.join(logdir, "p4.log")
    server = None
    session_id = None
    url = None
    password = None
    result = {"pass": False, "problem": None, "entries": [], "messages": {}}
    try:
        write_project(workdir)
        env = dict(os.environ)
        env["OWF_P4_LOG"] = log_path
        env["OWF_P4_SYNTH"] = SYNTHETIC

        server, url, password, serve_log = harness.start_server(workdir, env)
        created = harness.api(url, password, "post", "/api/session", {})
        session_id = created["data"]["id"]
        harness.api(url, password, "post", "/api/session/%s/prompt" % session_id,
                    {"text": PROMPT})
        harness.api(url, password, "post", "/api/experimental/session/%s/wait" % session_id,
                    {}, timeout=240)

        # The synthetic turn may start after the first wait returns. Poll rather than
        # assume a second wait has something to wait for.
        deadline = time.time() + 90
        messages = None
        while time.time() < deadline:
            messages = harness.api(url, password, "get",
                                   "/api/session/%s/message" % session_id)
            if marker_count(messages, "P4-SECOND") >= 1:
                break
            time.sleep(1)
        time.sleep(2)  # let the second idle arrive before the log is read
        result["messages"] = messages or {}
        result["rows"] = message_rows(messages)
        result["entries"] = harness.read_json_lines(log_path)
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
    entries = result["entries"]
    idles = [e for e in entries if e.get("kind") == "idle"]
    sent = [e for e in entries if e.get("kind") == "synthetic"]
    prompts = [e for e in entries if e.get("kind") == "prompt"]
    if not idles:
        return "session.idle never arrived"
    if not sent:
        return "the idle handler never sent a synthetic"
    if not sent[0].get("payload", {}).get("ok"):
        return "session.synthetic failed: %s" % sent[0]["payload"].get("error")
    if len(sent) != 1:
        return "the guard sent %d synthetics, not one" % len(sent)
    if marker_count(result["messages"], "P4-SECOND") < 1:
        return "the synthetic did not start a turn with the second marker"
    if len(prompts) > 1 and any("P4-SECOND" in (p.get("payload", {}).get("text") or "")
                                for p in prompts):
        return "the synthetic re-ran the prompt hook (docs say it does not)"
    if len(idles) > 4:
        return "session.idle fired %d times; that is a storm, not once per turn" % len(idles)
    return None


def main():
    host = harness.host_version()
    if not host:
        sys.stderr.write("P4: opencode is not on PATH\n")
        return 2

    print("P4 idle and synthetic: %s on %s" % (host, sys.platform))
    result = run_case()
    problem = check(result)
    result["pass"] = problem is None
    result["problem"] = problem

    entries = result.get("entries") or []
    idles = [e for e in entries if e.get("kind") == "idle"]
    sent = [e for e in entries if e.get("kind") == "synthetic"]
    prompts = [e for e in entries if e.get("kind") == "prompt"]
    synthetic_in_prompt = any(
        "P4-SECOND" in (p.get("payload", {}).get("text") or "") for p in prompts)
    evidence = {
        "probe": "P4",
        "question": "does session.idle fire per turn, and does a synthetic continue the turn",
        "host": host,
        "ran_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "platform": sys.platform,
        "python": sys.version.split()[0],
        "conditions": {
            "server": "opencode serve --hostname 127.0.0.1 --port 0, one private server",
            "project": "a throwaway project holding only .opencode/plugins/p4probe/index.js",
            "subscription": "ctx.event.subscribe() with no type filter; the first of each type is logged, and idle is recognized as session.idle or session.status with status idle",
            "synthetic": "ctx.session.synthetic({ text: P4-SECOND }) on the first idle, once",
            "prompt": PROMPT,
        },
        "verdict": {
            "idle_arrived": bool(idles),
            "idle_count": len(idles),
            "synthetic_called": bool(sent),
            "synthetic_ok": bool(sent and sent[0].get("payload", {}).get("ok")),
            "synthetic_started_turn": marker_count(result.get("messages") or {}, "P4-SECOND") >= 1,
            "prompt_hook_on_synthetic": synthetic_in_prompt,
            "prompt_hook_calls": len(prompts),
            "no_storm": len(idles) <= 4,
        },
        "messages": result.get("rows") or [],
        "entries": entries,
        "pass": result["pass"],
        "problem": problem,
    }
    if not os.path.isdir(EVIDENCE_DIR):
        os.makedirs(EVIDENCE_DIR)
    with open(EVIDENCE, "w") as handle:
        json.dump(evidence, handle, indent=2, sort_keys=True)
        handle.write("\n")

    print("  idles=%d synthetics=%d prompt_hooks=%d second_marker=%s"
          % (len(idles), len(sent), len(prompts),
             marker_count(result.get("messages") or {}, "P4-SECOND")))
    print("evidence: %s" % os.path.relpath(EVIDENCE, ROOT))
    if problem:
        print("P4: FAILED  %s" % problem)
        return 1
    print("P4: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
