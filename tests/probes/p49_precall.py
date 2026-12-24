#!/usr/bin/env python3
"""P49: what the host shows a plugin BEFORE a call runs, and whether a hook can hold the call.

The defect this prevents: P3 and P23 logged three fields they had picked themselves, and the
tracker read that as "the permission event carries `action` and `resources` only". A guard was
written off as not portable on the strength of a log that could not have shown otherwise. This
probe logs every key of every pre-call event, whatever it is.

It also measures what a queue needs: that a hook which takes its time holds that call and no
other, and what a refusal looks like from each event.

The model is a local stub that runs the calls named in the prompt, so nothing here is evidence
about a real model. Writes `evidence/p49_precall.json`. Exits 2 without opencode.
Python 3.6 floor (`owf/platform.md` § Header): no f-strings, no capture_output=, no text=.
"""

import json
import os
import shutil
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from socketserver import ThreadingMixIn

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)

import p1_prompt as harness  # noqa: E402

EVIDENCE = os.path.join(HERE, "evidence", "p49_precall.json")
HOLD = 25
SEEN = []

PLUGIN = """\
import fs from "node:fs";
const LOG = process.env.OWF_P49_LOG;
const HOLD = Number(process.env.OWF_P49_HOLD) * 1000;
function plain(value, depth) {
  if (typeof value === "function") return "[function]";
  if (value === null || typeof value !== "object") return value === undefined ? "[undefined]" : value;
  if (depth > 4) return "[deep]";
  if (Array.isArray(value)) return value.slice(0, 5).map((v) => plain(v, depth + 1));
  const out = {};
  for (const key in value) if (key !== "info" && key !== "env") out[key] = plain(value[key], depth + 1);
  return out;
}
function log(hook, event, extra) {
  fs.appendFileSync(LOG, JSON.stringify(Object.assign({ hook: hook, at: Date.now() / 1000,
    keys: Object.keys(event), event: plain(event, 0) }, extra || {})) + "\\n");
}
const wait = (ms) => new Promise((done) => setTimeout(done, ms));
async function act(name, event, text) {
  if (text.indexOf("HOLD-" + name) !== -1) { await wait(HOLD); log(name + ":released", event); }
  if (text.indexOf("THROW-" + name) !== -1) throw new Error("P49-THROWN by " + name);
}
export default {
  id: "owf.p49probe",
  async setup(ctx) {
    await ctx.tool.hook("execute.before", async (event) => {
      log("before", event);
      await act("before", event, JSON.stringify(event.input || {}));
    });
    await ctx.tool.hook("execute.after", (event) => { log("after", event); });
    await ctx.permission.hook("evaluate", async (event) => {
      log("evaluate", event);
      const text = JSON.stringify(event.resources || []);
      await act("evaluate", event, text);
      if (text.indexOf("DENY-evaluate") !== -1) {
        event.effect = "deny";
        event.message = "P49-DENIED";
      }
    });
    await ctx.shell.hook("create.before", async (event) => {
      log("create", event, { session_in_env: (event.env || {}).OPENCODE_SESSION_ID || null });
      await act("create", event, event.command);
    });
  },
};
"""


def text_of(message):
    content = message.get("content") or ""
    if isinstance(content, str):
        return content
    return "".join(part.get("text") or "" for part in content)


class Model(ThreadingMixIn, HTTPServer):
    daemon_threads = True


class Stub(BaseHTTPRequestHandler):
    """Runs the calls listed after `CALLS ` in the last user message, one per request."""

    def log_message(self, *args):
        pass

    def do_POST(self):
        size = int(self.headers.get("content-length") or 0)
        body = json.loads(self.rfile.read(size).decode("utf-8"))
        messages = body.get("messages") or []
        SEEN.append(messages)
        last = max([i for i, m in enumerate(messages) if m.get("role") == "user"
                    and "CALLS " in text_of(m)] or [-1])
        # A title request quotes the prompt with more text after it, so only the list is read.
        calls = json.JSONDecoder().raw_decode(
            text_of(messages[last]).split("CALLS ", 1)[1])[0] if last >= 0 else []
        done = sum(len(m.get("tool_calls") or []) for m in messages[last + 1:])
        delta, finish = {"content": "STUB-DONE"}, "stop"
        if body.get("tools") and done < len(calls):
            name, arguments = calls[done]
            delta = {"tool_calls": [{"index": 0, "id": "call_%d_%d" % (len(SEEN), done),
                                     "type": "function", "function": {
                                         "name": name, "arguments": json.dumps(arguments)}}]}
            finish = "tool_calls"
        self.send_response(200)
        self.send_header("content-type", "text/event-stream")
        self.end_headers()
        for piece, reason in ((dict(delta, role="assistant"), None), ({}, finish)):
            self.wfile.write(("data: %s\n\n" % json.dumps({
                "id": "stub", "object": "chat.completion.chunk", "created": 1, "model": "stub",
                "choices": [{"index": 0, "delta": piece, "finish_reason": reason}],
            })).encode("utf-8"))
        self.wfile.write(b"data: [DONE]\n\n")


def boot(base, plugin, extra):
    """(server, url, password, project, stub) on throwaway config, data and state."""
    stub = Model(("127.0.0.1", 0), Stub)
    thread = threading.Thread(target=stub.serve_forever)
    thread.daemon = True
    thread.start()
    root = os.path.join(base, "project")
    os.makedirs(os.path.join(root, ".opencode", "plugins", "probe"))
    with open(os.path.join(root, ".opencode", "plugins", "probe", "index.js"), "w") as handle:
        handle.write(plugin)
    with open(os.path.join(root, "notes.md"), "w") as handle:
        handle.write("one\n")
    config = os.path.join(base, "config", "opencode")
    os.makedirs(config)
    os.makedirs(os.path.join(base, "home"))
    with open(os.path.join(config, "opencode.json"), "w") as handle:
        json.dump({"update": "disable", "model": "stub/stub", "providers": {"stub": {
            "name": "stub", "package": "aisdk:@ai-sdk/openai-compatible",
            "settings": {"baseURL": "http://127.0.0.1:%d/v1" % stub.server_port,
                         "apiKey": "none"},
            "models": {"stub": {"name": "stub", "capabilities": {"tools": True},
                                "limit": {"context": 200000, "output": 4096}}}}}}, handle)
    env = dict(os.environ, HOME=os.path.join(base, "home"),
               XDG_CONFIG_HOME=os.path.join(base, "config"),
               XDG_DATA_HOME=os.path.join(base, "data"),
               XDG_STATE_HOME=os.path.join(base, "state"),
               XDG_CACHE_HOME=os.path.join(base, "cache"), **extra)
    server, url, password, log = harness.start_server(root, env)
    return server, url, password, root, stub


def main():
    host = harness.host_version()
    if not host:
        print("SKIP: opencode is not on PATH")
        return 2
    base = tempfile.mkdtemp(prefix="owf-p49-")
    log = os.path.join(base, "events.jsonl")
    server = stub = None
    problem, checks, evidence = None, {}, {}
    try:
        server, url, password, root, stub = boot(
            base, PLUGIN, {"OWF_P49_LOG": log, "OWF_P49_HOLD": str(HOLD)})

        def run(calls, wait=True):
            made = harness.api(url, password, "post", "/api/session",
                               {"location": {"directory": root}})
            session = (made.get("data") or made)["id"]
            harness.api(url, password, "post", "/api/session/%s/prompt" % session,
                        {"text": "CALLS " + json.dumps(calls)})
            if wait:
                finish(session)
            return session

        def finish(session):
            harness.api(url, password, "post", "/api/experimental/session/%s/wait" % session,
                        {}, timeout=120)

        def parts(session):
            data = harness.api(url, password, "get", "/api/session/%s/message" % session)
            return [part for m in data["data"] if m.get("type") == "assistant"
                    for part in m.get("content") or [] if part.get("type") == "tool"]

        def of(session, hook):
            return [row for row in harness.read_json_lines(log) if row["hook"] == hook
                    and (row["event"].get("sessionID") == session
                         or row.get("session_in_env") == session)]

        plain = run([["shell", {"command": "echo P49-PLAIN", "timeout": 300000}],
                     ["edit", {"path": "notes.md", "oldString": "one", "newString": "two"}]])
        # Held calls run while a second session makes a quick one.
        held = dict((name, run([["shell", {"command": "date +%%s.%%N; : HOLD-%s" % name,
                                           "timeout": 5000}]], wait=False))
                    for name in ("before", "evaluate", "create"))
        time.sleep(3)
        started = time.time()
        run([["shell", {"command": "echo P49-QUICK"}]])
        quick = time.time() - started
        for session in held.values():
            finish(session)
        refused = dict((name, run([["shell", {"command": "touch %s; : %s" % (
            os.path.join(base, name), name)}]]))
            for name in ("THROW-before", "THROW-evaluate", "THROW-create", "DENY-evaluate"))

        rows = harness.read_json_lines(log)
        evaluate = of(plain, "evaluate")
        before = of(plain, "before")
        create = [r for r in rows if r["hook"] == "create"
                  and "P49-PLAIN" in r["event"].get("command", "")]
        sources = [(r["event"].get("source") or {}).get("id") for r in evaluate]
        ids = [r["event"].get("id") for r in before]
        evidence = {
            "evaluate_keys": sorted(set(k for r in evaluate for k in r["keys"])),
            "before_keys": sorted(set(k for r in before for k in r["keys"])),
            "create_keys": sorted(set(k for r in create for k in r["keys"])),
            "evaluate_shell": next((r["event"] for r in evaluate
                                    if r["event"]["action"] == "shell"), None),
            "before_shell_input": before[0]["event"]["input"] if before else None,
            "create_event": create[0]["event"] if create else None,
            "create_session_in_env": bool(create and create[0]["session_in_env"]),
            "order": [r["hook"] for r in rows if r["at"] < rows[0]["at"] + 30][:4],
            "quick_seconds_while_three_held": round(quick, 2),
        }
        for name, session in held.items():
            tool = parts(session)
            state = tool[0].get("state") if tool else {}
            asked = of(session, name) or [r for r in rows if r["hook"] == name
                                          and "HOLD-" + name in json.dumps(r["event"])]
            words = "".join(c.get("text") or "" for c in state.get("content") or [])
            try:
                ran = float(words.split()[0])
            except (ValueError, IndexError):
                ran = 0
            evidence["held_by_" + name] = {
                "status": state.get("status"), "seconds": round(ran - asked[0]["at"], 1)
                if ran and asked else None, "output": words[:200]}
            checks["a_hold_in_%s_delays_the_call" % name] = bool(
                ran and asked and HOLD - 1 < ran - asked[0]["at"] < HOLD + 15)
        for name, session in refused.items():
            tool = parts(session)
            evidence[name] = {"ran": os.path.exists(os.path.join(base, name)),
                              "state": json.dumps(tool[0].get("state") if tool else None)[:500]}
            checks[name.replace("-", "_") + "_stops_the_call"] = not evidence[name]["ran"]
        checks["evaluate_names_the_session"] = "sessionID" in evidence["evaluate_keys"]
        checks["evaluate_names_the_call"] = bool(sources) and all(s in ids for s in sources)
        checks["before_carries_the_timeout"] = \
            (evidence["before_shell_input"] or {}).get("timeout") == 300000
        checks["other_sessions_are_not_held"] = quick < HOLD - 5
    except Exception as exc:
        problem = "run failed: %r" % exc
    finally:
        harness.stop_server(server)
        if stub:
            stub.shutdown()
            stub.server_close()
        shutil.rmtree(base, ignore_errors=True)
    with open(EVIDENCE, "w") as handle:
        handle.write(json.dumps({"probe": "P49", "host": host, "hold_seconds": HOLD,
                                 "checks": checks, "problem": problem, "measured": evidence,
                                 "ran_at": time.strftime("%Y-%m-%dT%H:%M:%S%z")},
                                indent=1, sort_keys=True) + "\n")
    for name in sorted(checks):
        print("  %-42s %s" % (name, "PASS" if checks[name] else "FAIL"))
    if problem:
        print("problem: " + problem)
    return 0 if checks and all(checks.values()) and not problem else 1


if __name__ == "__main__":
    sys.exit(main())
