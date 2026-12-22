#!/usr/bin/env python3
"""P44: the shipped plugin on a real `opencode serve`, with a stub model.

The defect this exists to prevent: from 8f49326 (2026-12-13) the prompt hook threw as soon as a
project held a second session, so no turn was recorded, gated or judged for eight days, while
every unit test passed. The unit tests boot one session against a fake host whose message shape
was itself wrong. This probe uses the host's own shapes and several sessions, and because the
model is a local stub it costs nothing and finishes in under a minute.

Checks, and the facts they record (owf/platform.md F44 to F47):
  no_plugin_error           nothing the plugin catches was written to the server log
  every_prompt_recorded     each prompt has its `turn` record, second session included
  child_report_landed       a background subagent's row closes with its report
  projects_are_isolated     a session is indexed only in its own project
  system_prompt_is_stable   the system prompt is byte-identical for the whole session, so the
                            provider's prompt cache is not thrown away mid-turn

Writes `tests/probes/evidence/p44_stub_host.json`. Exits 2 without opencode on PATH.
Python 3.6 floor (`owf/platform.md` § Header): no f-strings, no capture_output=, no text=.
"""

import glob
import json
import os
import shutil
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

HERE = os.path.dirname(os.path.realpath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)

import p1_prompt as harness  # noqa: E402

EVIDENCE = os.path.join(HERE, "evidence", "p44_stub_host.json")
REPORT = "STUB-REPLY"
FIRST = "Please port the passages module from the source into this project right now, all of it."
SPAWN = "USE-SPAWN please send the review of this module to a helper and say what came back."
AGAIN = "Please carry on with the port of the module and tell me which parts are left to do."
SECOND = "Please rename the helper function in the module and update every one of its callers."
OTHER = "Please tidy the configuration loader in this second project and explain what changed."

REQUESTS = []


def text_of(message):
    content = message.get("content") or ""
    if isinstance(content, str):
        return content
    return "".join(part.get("text") or "" for part in content)


class Stub(BaseHTTPRequestHandler):
    """An OpenAI-compatible stream: a subagent call when asked for one, else a short reply."""

    def log_message(self, *args):
        pass

    def do_POST(self):
        size = int(self.headers.get("content-length") or 0)
        body = json.loads(self.rfile.read(size).decode("utf-8"))
        REQUESTS.append(body)
        messages = body.get("messages") or []
        asked = [text_of(m) for m in messages if m.get("role") == "user"]
        names = [(tool.get("function") or {}).get("name") for tool in body.get("tools") or []]
        delta, finish = {"content": REPORT}, "stop"
        if (asked and "USE-SPAWN" in asked[-1] and messages[-1].get("role") == "user"
                and "subagent" in names):
            arguments = {"agent": "general", "description": "review", "prompt": "say hi"}
            delta = {"tool_calls": [{"index": 0, "id": "call_%d" % len(REQUESTS),
                                     "type": "function",
                                     "function": {"name": "subagent",
                                                  "arguments": json.dumps(arguments)}}]}
            finish = "tool_calls"
        self.send_response(200)
        self.send_header("content-type", "text/event-stream")
        self.end_headers()
        for piece, reason in ((dict(delta, role="assistant"), None), ({}, finish)):
            chunk = {"id": "stub", "object": "chat.completion.chunk", "created": 1,
                     "model": "stub",
                     "choices": [{"index": 0, "delta": piece, "finish_reason": reason}]}
            self.wfile.write(("data: %s\n\n" % json.dumps(chunk)).encode("utf-8"))
        self.wfile.write(b"data: [DONE]\n\n")


def make_project(base, name):
    root = os.path.join(base, name)
    plugins = os.path.join(root, ".opencode", "plugins")
    os.makedirs(plugins)
    shutil.copytree(os.path.join(ROOT, "owf", "plugin"), os.path.join(plugins, "owf"))
    # The plugin reads its tables from `../data`, or from the installed `owf/data`.
    shutil.copytree(os.path.join(ROOT, "owf", "data"), os.path.join(plugins, "data"))
    return root


def settle(limit=8):
    """Wait until the stub has had no new request for a second."""
    start, seen = time.time(), -1
    time.sleep(1.2)
    while time.time() - start < limit and len(REQUESTS) != seen:
        seen = len(REQUESTS)
        time.sleep(1)


def load(path):
    with open(path) as handle:
        return json.load(handle)


def state(root, *parts):
    return os.path.join(root, ".opencode", "workforce", *parts)


def main():
    version = harness.host_version()
    if not version:
        print("SKIP: opencode is not on PATH")
        return 2
    base = tempfile.mkdtemp(prefix="owf-p44-")
    stub = HTTPServer(("127.0.0.1", 0), Stub)
    thread = threading.Thread(target=stub.serve_forever)
    thread.daemon = True
    thread.start()
    server = None
    try:
        one, two = make_project(base, "one"), make_project(base, "two")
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
        env = dict(os.environ, HOME=os.path.join(base, "home"), OWF_JURY="off",
                   OWF_BIN="/nonexistent", XDG_CONFIG_HOME=os.path.join(base, "config"),
                   XDG_DATA_HOME=os.path.join(base, "data"),
                   XDG_STATE_HOME=os.path.join(base, "state"),
                   XDG_CACHE_HOME=os.path.join(base, "cache"))
        server, url, password, log = harness.start_server(one, env)

        def session(root):
            made = harness.api(url, password, "POST", "/api/session",
                               {"location": {"directory": root}})
            return (made.get("data") or made)["id"]

        def ask(session_id, text):
            harness.api(url, password, "POST", "/api/session/%s/prompt" % session_id,
                        {"text": text})
            settle()

        first = session(one)
        ask(first, FIRST)
        ask(first, SPAWN)
        second = session(one)
        ask(second, SECOND)
        other = session(two)
        ask(other, OTHER)
        ask(first, AGAIN)

        with open(log) as handle:
            errors = [line.strip() for line in handle
                      if line.startswith("owf.") and "Error" in line]
        prompts = {}
        for root, session_id in ((one, first), (one, second), (two, other)):
            path = state(root, "ledger", session_id + ".jsonl")
            count = 0
            if os.path.exists(path):
                with open(path) as handle:
                    count = sum('"source":"prompt"' in line for line in handle)
            prompts[session_id] = count
        agents = []
        for path in glob.glob(state(one, "issues", first + ".json")):
            for issue in load(path)["issues"]:
                agents.extend(issue.get("agents") or [])
        indexed = [sorted(load(state(root, "issues", "index.json"))["sessions"])
                   if os.path.exists(state(root, "issues", "index.json")) else []
                   for root in (one, two)]
        systems = set(text_of(body["messages"][0]) for body in REQUESTS
                      if body.get("tools") and any(FIRST in text_of(m)
                                                   for m in body["messages"][1:2]))
        checks = {
            "no_plugin_error": not errors,
            "every_prompt_recorded": [prompts[s] for s in (first, second, other)] == [3, 1, 1],
            "child_report_landed": [(a.get("state"), a.get("report")) for a in agents]
            == [("returned", REPORT)],
            "projects_are_isolated": indexed[1] == [other] and other not in indexed[0],
            "system_prompt_is_stable": len(systems) == 1,
        }
        evidence = {"probe": "P44", "host": version, "checks": checks, "errors": errors[:10],
                    "prompts_recorded": sorted(prompts.values()), "requests": len(REQUESTS),
                    "distinct_system_prompts": len(systems),
                    "ran_at": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
        with open(EVIDENCE, "w") as handle:
            handle.write(json.dumps(evidence, indent=1, sort_keys=True) + "\n")
        for name in sorted(checks):
            print("%s %s" % ("pass" if checks[name] else "FAIL", name))
        return 0 if all(checks.values()) else 1
    finally:
        harness.stop_server(server)
        stub.shutdown()
        stub.server_close()
        shutil.rmtree(base, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
