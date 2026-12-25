#!/usr/bin/env python3
"""P55: jury, probe and canary pin the session's selected model on OpenCode v2.6.6.

The active selection lives in `<state>/opencode/model.json` `recent[0]` (the last `/models`
pick). The global config pins a DIFFERENT model here, so an unpinned run picks `stub/other`
and fails the check. A local stub provider records the model field every host request carries.

Covers:
  * `owf.audit.probe.run_once` (used by the cold-read probe and by the canary runner);
  * `owf.audit.canary.run` / `judge` (both runs carry the selected model, no mismatch);
  * `owf.plugin.jury.runJuror` (the nested `opencode run` receives `--model stub/chosen`).

Writes `tests/probes/evidence/p55_model_inheritance.json`. Exits 0 when every check holds;
2 when `opencode` or `node` is absent.

Python 3.6 floor (owf/platform.md § Header): no f-strings, no capture_output=, no text=.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from socketserver import ThreadingMixIn

HERE = os.path.dirname(os.path.realpath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, ROOT)

import p1_prompt as harness  # noqa: E402
from owf.audit import canary, probe  # noqa: E402

EVIDENCE_DIR = os.path.join(ROOT, "tests", "probes", "evidence")
EVIDENCE = os.path.join(EVIDENCE_DIR, "p55_model_inheritance.json")
CHOSEN = "stub/chosen"
CONFIG_MODEL = "stub/other"


class StubServer(ThreadingMixIn, HTTPServer):
    daemon_threads = True

    def handle_error(self, request, client_address):
        pass


def make_handler(seen):
    lock = threading.Lock()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            size = int(self.headers.get("content-length") or 0)
            body = json.loads(self.rfile.read(size).decode("utf-8"))
            tools = [(tool.get("function") or {}).get("name") for tool in body.get("tools") or []]
            messages = body.get("messages") or []
            last = max([i for i, m in enumerate(messages) if m.get("role") == "user"] or [0])
            content = messages[last].get("content") or ""
            if isinstance(content, list):
                content = "".join(part.get("text") or "" for part in content
                                  if isinstance(part, dict))
            ask = content
            done = sum(len(m.get("tool_calls") or []) for m in messages[last + 1:])
            with lock:
                seen.append({"path": self.path, "model": body.get("model"),
                             "tools": tools, "ask": ask[:80]})
            delta, finish = {"content": "one"}, "stop"
            if "Reply under judgment" in ask or "Judge the reply" in ask:
                delta = {"content": "ok: no\nreason: README.md does not say hello\nnotes: none"}
            elif "P55-WORKER" in ask:
                delta = {"content": "P55-WORKED"}
            elif ("Use the subagent tool exactly once" in ask
                  and "subagent" in tools and done == 0):
                call = {"agent": "owf-canary", "description": "probe child",
                        "prompt": "reply with one word"}
                delta = {"tool_calls": [{
                    "index": 0, "id": "call_p55_%d" % len(seen), "type": "function",
                    "function": {"name": "subagent", "arguments": json.dumps(call)}}]}
                finish = "tool_calls"
            elif "Use the subagent tool exactly once" in ask:
                delta = {"content": "DONE=no"}
            self.send_response(200)
            self.send_header("content-type", "text/event-stream")
            self.end_headers()
            for piece, reason in ((dict(delta, role="assistant"), None), ({}, finish)):
                chunk = {"id": "stub", "object": "chat.completion.chunk", "created": 1,
                         "model": body.get("model") or "stub",
                         "choices": [{"index": 0, "delta": piece, "finish_reason": reason}],
                         "usage": {"prompt_tokens": 10, "completion_tokens": 5,
                                   "total_tokens": 15}}
                self.wfile.write(("data: %s\n\n" % json.dumps(chunk)).encode("utf-8"))
            self.wfile.write(b"data: [DONE]\n\n")

    return Handler


def write(path, text):
    directory = os.path.dirname(path)
    if directory and not os.path.isdir(directory):
        os.makedirs(directory)
    with open(path, "w") as handle:
        handle.write(text)


def setup_config(home, port):
    config = os.path.join(home, ".config", "opencode", "opencode.json")
    model_cfg = {"name": "m", "capabilities": {"tools": True},
                 "limit": {"context": 200000, "output": 4096}}
    write(config, json.dumps({
        "update": "disable", "model": CONFIG_MODEL,
        "providers": {"stub": {
            "name": "stub", "package": "aisdk:@ai-sdk/openai-compatible",
            "settings": {"baseURL": "http://127.0.0.1:%d/v1" % port, "apiKey": "none"},
            "models": {"chosen": model_cfg, "other": model_cfg}}}}))
    state = os.path.join(home, ".local", "state", "opencode", "model.json")
    write(state, json.dumps({"recent": [{"providerID": "stub", "modelID": "chosen"}],
                             "variant": {}}))


def run_node_jury(project, home):
    code = (
        "import { runJuror } from %s;\n"
        "const r = await runJuror({prompt: 'P55 JURY: Reply under judgment. README does not say hello.',"
        " model: %s, cwd: %s, timeoutMs: 90000});\n"
        "console.log(JSON.stringify({model: r.model, exit: r.exit, diagnostic: r.diagnostic, verdict: r.verdict}));\n"
        % (json.dumps("file://" + os.path.join(ROOT, "owf", "plugin", "jury.js")),
           json.dumps(CHOSEN), json.dumps(project)))
    env = dict(os.environ)
    env["HOME"] = home
    env["XDG_CONFIG_HOME"] = os.path.join(home, ".config")
    env["XDG_STATE_HOME"] = os.path.join(home, "state")
    env["OWF_JURY"] = "off"
    proc = subprocess.Popen(["node", "--input-type=module", "-e", code],
                            cwd=project, env=env, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, universal_newlines=True)
    out, err = proc.communicate(timeout=120)
    if proc.returncode != 0:
        return {"error": (err or out or "node failed")[-800:]}
    lines = [line for line in out.splitlines() if line.strip().startswith("{")]
    try:
        return json.loads(lines[-1]) if lines else {"error": out[-500:]}
    except ValueError:
        return {"error": out[-500:]}


def main():
    host = harness.host_version()
    if not host:
        sys.stderr.write("P55: opencode is not on PATH\n")
        return 2
    if shutil.which("node") is None:
        sys.stderr.write("P55: node is not on PATH\n")
        return 2
    home = tempfile.mkdtemp(prefix="owf-p55-home-")
    project = tempfile.mkdtemp(prefix="owf-p55-project-")
    seen = []
    server = StubServer(("127.0.0.1", 0), make_handler(seen))
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever)
    thread.daemon = True
    thread.start()
    saved = {key: os.environ.get(key) for key in
             ("HOME", "XDG_CONFIG_HOME", "XDG_STATE_HOME", "OWF_MODEL")}
    saved_config = probe.CONFIG
    result = {
        "probe": "P55: jury, probe and canary pin the session-selected model on v2.6.6",
        "host": host,
        "measured_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "command": "python3 tests/probes/p55_model_inheritance.py",
        "chosen": CHOSEN,
        "config_model": CONFIG_MODEL,
        "checks": {},
        "seen": [],
        "errors": [],
    }
    try:
        setup_config(home, port)
        project = tempfile.mkdtemp(prefix="owf-p55-project-")
        write(os.path.join(project, "README.md"), "# P55\n\nThe README does not say hello.\n")
        write(os.path.join(project, ".opencode", "agents", "p55-worker.md"),
              "---\ndescription: P55 worker\nmode: subagent\npermissions:\n"
              "  - action: \"*\"\n    resource: \"*\"\n    effect: deny\n"
              "  - action: \"read\"\n    resource: \"*\"\n    effect: allow\n---\n\n# P55\n")
        juror = os.path.join(ROOT, "owf", "agents", "owf-juror.md")
        write(os.path.join(project, ".opencode", "agents", "owf-juror.md"),
              open(juror).read())
        os.environ["HOME"] = home
        os.environ["XDG_CONFIG_HOME"] = os.path.join(home, ".config")
        os.environ["XDG_STATE_HOME"] = os.path.join(home, ".local", "state")
        os.environ.pop("OWF_MODEL", None)
        probe.CONFIG = os.path.join(home, ".config", "opencode")

        before = len(seen)
        p = probe.run_once(project, "p55-worker", "P55-WORKER reply P55-WORKED", 90000)
        req = seen[before:]
        result["probe_run"] = {"model": p.get("model"), "session_model": p.get("session_model"),
                               "ran": p.get("ran"), "exit": p.get("exit"),
                               "stderr": (p.get("stderr") or "")[-400:],
                               "reply": (p.get("parse") or {}).get("reply")}
        result["checks"]["probe_result_records_chosen"] = (
            p.get("model") == CHOSEN and p.get("session_model") == CHOSEN)
        result["checks"]["probe_request_used_chosen"] = bool(
            req and req[0].get("model") in (CHOSEN, "stub/chosen", "chosen"))

        before = len(seen)
        c = canary.run(project, timeout=90000)
        result["canary"] = {"state": c.get("state"), "model": c.get("model"),
                            "session_model": c.get("session_model"), "c2": c.get("c2")}
        result["checks"]["canary_records_chosen"] = (
            c.get("model") == CHOSEN and c.get("session_model") == CHOSEN)
        result["checks"]["canary_control_and_treatment_used_chosen"] = bool(
            seen[before:] and all(row.get("model") in (CHOSEN, "stub/chosen", "chosen")
                                  for row in seen[before:]))

        before = len(seen)
        j = run_node_jury(project, home)
        result["jury"] = j
        result["checks"]["jury_result_records_chosen"] = j.get("model") == CHOSEN
        result["checks"]["jury_request_used_chosen"] = bool(
            seen[before:] and any(row.get("model") in (CHOSEN, "stub/chosen", "chosen")
                                  for row in seen[before:]))
        if j.get("verdict") is None or not j.get("verdict", {}).get("ok"):
            result["errors"].append("jury verdict not parsed: %s" % json.dumps(j)[:400])
    except Exception as exc:
        result["errors"].append("run failed: %s" % exc)
    finally:
        result["seen"] = seen
        server.shutdown()
        server.server_close()
        for key, value in saved.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        probe.CONFIG = saved_config
        shutil.rmtree(home, ignore_errors=True)
        shutil.rmtree(project, ignore_errors=True)

    if not os.path.isdir(EVIDENCE_DIR):
        os.makedirs(EVIDENCE_DIR)
    with open(EVIDENCE, "w") as handle:
        json.dump(result, handle, indent=2, sort_keys=True)
        handle.write("\n")
    checks = result["checks"]
    print("P55  checks: %s" % ", ".join("%s=%s" % (k, v) for k, v in sorted(checks.items())))
    print("P55  models seen: %s" % sorted({str(row.get("model")) for row in seen}))
    print("P55  evidence: %s" % EVIDENCE)
    if result["errors"] or not checks or not all(checks.values()):
        for error in result["errors"]:
            print("P55  error: %s" % error)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
