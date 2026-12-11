#!/usr/bin/env python3
"""P5: does `ctx.session.context` expose the turn's reply and tool calls at the end?

The gate needs two facts when a turn ends: what the turn said, and what it ran. The ledger
already has the tool calls from its own hook, but the gate should be able to read the
session's own record rather than trust a parallel count. The jury needs the reply text, and
it must be the FINAL text, not a model call's draft.

The probe triggers on `session.execution.succeeded` (F9), calls `ctx.session.context`, and
logs a summary: message types, text, and each tool part's name, status and input keys. The
prompt asks for one read, one shell and a marker reply.

Writes `tests/probes/evidence/p5_context.json`. Exits 0 only when the text and both tool
parts are visible at the end of the turn.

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
EVIDENCE = os.path.join(EVIDENCE_DIR, "p5_context.json")

PROMPT = (
    "Use the read tool on README.md, then use the shell tool to run this command: "
    "printf P5-OK\nThen reply with exactly P5-DONE. Use no other tools."
)
README = "# P5 probe fixture\n\nThe reply marker is P5-DONE.\n"

PLUGIN = """\
// Written by tests/probes/p5_context.py. On the turn-end event, read the session's own
// context and write a summary. No synthetic, so this probe cannot start another turn.
import fs from "node:fs";

const LOG = process.env.OWF_P5_LOG || "/nonexistent/owf-p5.log";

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

function summarise(messages) {
  return (messages || []).map((message) => ({
    id: message.id,
    type: message.type,
    agent: message.agent,
    parts: (message.content || []).map((part) => {
      if (part.type === "tool") {
        const state = part.state || {};
        return {
          type: "tool",
          name: part.name,
          status: state.status,
          input: state.input,
          outputKeys: Object.keys(state.output || {}),
          executed: part.executed,
        };
      }
      if (part.type === "text") {
        return { type: "text", text: String(part.text || "").slice(0, 300) };
      }
      if (part.type === "reasoning") {
        return { type: "reasoning", chars: String(part.text || "").length };
      }
      return { type: part.type };
    }),
  }));
}

export default {
  id: "owf.p5probe",
  async setup(ctx) {
    const read = new Set();
    await ctx.session.hook("prompt", (event) => {
      log("prompt", { sessionID: event.sessionID, text: event.prompt && event.prompt.text });
    });
    const controller = new AbortController();
    void (async () => {
      try {
        for await (const event of ctx.event.subscribe({ signal: controller.signal })) {
          if (!event || event.type !== "session.execution.succeeded") continue;
          const sessionID = event.data && event.data.sessionID;
          if (!sessionID || read.has(sessionID)) continue;
          read.add(sessionID);
          try {
            const messages = await ctx.session.context({ sessionID: sessionID });
            log("context", { sessionID: sessionID, count: messages.length, messages: summarise(messages) });
          } catch (error) {
            log("context-error", { sessionID: sessionID, error: String(error) });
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
    plugin_dir = os.path.join(workdir, ".opencode", "plugins", "p5probe")
    os.makedirs(plugin_dir)
    with open(os.path.join(plugin_dir, "index.js"), "w") as handle:
        handle.write(PLUGIN)
    with open(os.path.join(workdir, "README.md"), "w") as handle:
        handle.write(README)


def all_text(context):
    texts = []
    for message in context.get("messages") or []:
        for part in message.get("parts") or []:
            if part.get("type") == "text" and part.get("text"):
                texts.append(part["text"])
    return "\n".join(texts)


def tool_parts(context):
    return [part for message in (context.get("messages") or [])
            for part in (message.get("parts") or []) if part.get("type") == "tool"]


def run_case():
    workdir = tempfile.mkdtemp(prefix="owf-p5-")
    logdir = tempfile.mkdtemp(prefix="owf-p5-logs-")
    log_path = os.path.join(logdir, "p5.log")
    server = None
    session_id = None
    url = None
    password = None
    result = {"pass": False, "problem": None, "entries": [], "api": {}}
    try:
        write_project(workdir)
        env = dict(os.environ)
        env["OWF_P5_LOG"] = log_path

        server, url, password, serve_log = harness.start_server(workdir, env)
        created = harness.api(url, password, "post", "/api/session", {})
        session_id = created["data"]["id"]
        harness.api(url, password, "post", "/api/session/%s/prompt" % session_id,
                    {"text": PROMPT})
        harness.api(url, password, "post", "/api/experimental/session/%s/wait" % session_id,
                    {}, timeout=240)
        time.sleep(2)
        result["api"] = harness.api(url, password, "get",
                                    "/api/session/%s/message" % session_id) or {}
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
    contexts = [e for e in result["entries"] if e.get("kind") == "context"]
    if not contexts:
        return "ctx.session.context was never read at the turn end"
    context = contexts[-1]["payload"]
    if not context.get("count"):
        return "the context is empty"
    if "P5-DONE" not in all_text(context):
        return "the turn's final reply text is not in the context"
    tools = tool_parts(context)
    names = [part.get("name") for part in tools]
    if "read" not in names:
        return "the read call is not in the context (saw %s)" % names
    if "shell" not in names:
        return "the shell call is not in the context (saw %s)" % names
    for part in tools:
        if part.get("name") in ("read", "shell"):
            if part.get("status") != "completed":
                return "a tool part did not carry status completed: %r" % part
            if not part.get("input"):
                return "a tool part carried no input"
    return None


def main():
    host = harness.host_version()
    if not host:
        sys.stderr.write("P5: opencode is not on PATH\n")
        return 2

    print("P5 context: %s on %s" % (host, sys.platform))
    result = run_case()
    problem = check(result)
    result["pass"] = problem is None
    result["problem"] = problem

    contexts = [e for e in result["entries"] if e.get("kind") == "context"]
    context = contexts[-1]["payload"] if contexts else {}
    tools = tool_parts(context)
    evidence = {
        "probe": "P5",
        "question": "does ctx.session.context expose the final reply and the turn's tool calls",
        "host": host,
        "ran_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "platform": sys.platform,
        "python": sys.version.split()[0],
        "conditions": {
            "server": "opencode serve --hostname 127.0.0.1 --port 0, one private server",
            "project": "a throwaway project holding only .opencode/plugins/p5probe/index.js",
            "trigger": "session.execution.succeeded (F9)",
            "prompt": PROMPT,
        },
        "verdict": {
            "context_read": bool(contexts),
            "message_count": context.get("count"),
            "reply_text_present": "P5-DONE" in all_text(context),
            "tool_names": [part.get("name") for part in tools],
            "tool_statuses": sorted(set(str(part.get("status")) for part in tools)),
            "tool_input_present": all(bool(part.get("input")) for part in tools),
        },
        "context": context,
        "entries": result["entries"],
        "api_message_count": len((result.get("api") or {}).get("data") or []),
        "pass": result["pass"],
        "problem": problem,
    }
    if not os.path.isdir(EVIDENCE_DIR):
        os.makedirs(EVIDENCE_DIR)
    with open(EVIDENCE, "w") as handle:
        json.dump(evidence, handle, indent=2, sort_keys=True)
        handle.write("\n")

    print("  messages=%s tools=%s reply=%s"
          % (context.get("count"), evidence["verdict"]["tool_names"],
             evidence["verdict"]["reply_text_present"]))
    print("evidence: %s" % os.path.relpath(EVIDENCE, ROOT))
    if problem:
        print("P5: FAILED  %s" % problem)
        return 1
    print("P5: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
