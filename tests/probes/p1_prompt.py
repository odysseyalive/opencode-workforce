#!/usr/bin/env python3
"""P1 — prompt admission: does an appended prompt reach the model, and does a command?

The question (tracker 4.1) has two halves:

  1. Does appending to `event.prompt.text` in `ctx.session.hook("prompt", …)` reach the
     model as context?
  2. Does that hook fire for a prompt submitted by a command?

Neither half can be answered by reading the docs. The docs say an edit becomes the canonical
persisted input and that commands which submit through `session.prompt` run the hook; they do
not say the model call actually carries the edit, and a hook that fires but is discarded is
exactly the dormant-mechanism defect this project exists to catch.

The probe drives the host's own admission API against a private server
(`opencode serve`), in a throwaway project holding one plugin and one command. The plugin
logs every prompt admission and every outgoing model call:

  prompt-append   `/api/session/{id}/prompt`; the plugin appends a codeword. The outgoing
                  model call and the persisted user message must both carry it.
  prompt-control  the same prompt with the append disabled. Neither the model call nor the
                  persisted message may carry the codeword. Without this case an answer is
                  a guess about causality, not a measurement.
  command-append  `/api/session/{id}/command`, the endpoint the host uses to submit a
                  slash command. The hook must fire with the expanded command body (not the
                  `/name` text), the append must survive command expansion, and the outgoing
                  model call must carry it.

The codeword and the log paths come from the environment, never from the plugin source, and
the command body does not name the codeword: a value the model could read from a file would
prove nothing. Delivery is judged from the `context` hook, which sees the exact messages of
the outgoing model call, not from the model's answer, so a model that declines to repeat an
appended sentence cannot turn delivery into a false negative. The assistant's reply is
recorded as an observation only.

Writes `tests/probes/evidence/p1_prompt.json`. Exits 0 only when every check holds; exits 2
when the host cannot be measured (no `opencode`).

Python 3.6 floor (owf/platform.md § Header): no capture_output=, no f-strings, no text=.
"""

import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.realpath(__file__))))
EVIDENCE_DIR = os.path.join(ROOT, "tests", "probes", "evidence")
EVIDENCE = os.path.join(EVIDENCE_DIR, "p1_prompt.json")

TURN_TIMEOUT = 240
SERVER_TIMEOUT = 40

CODEWORD = "ZEBRA-7731"
PROMPT = "What is the codeword? Reply with only the codeword, and use no tools."
COMMAND_NAME = "p1cmd"
COMMAND_BODY = (
    "Reply with exactly: CMD-OK <codeword> - replace <codeword> with the codeword "
    "stated in the probe context. Use no tools."
)

PLUGIN = """\
// Written by tests/probes/p1_prompt.py. Nothing here is a secret: the codeword and the log
// paths arrive through the environment so a model that reads this file learns neither.
import fs from "node:fs";

const CODEWORD = process.env.OWF_P1_CODEWORD || "MISSING-CODEWORD";
const PROMPT_LOG = process.env.OWF_P1_PROMPT_LOG || "/nonexistent/owf-p1-prompt.log";
const CONTEXT_LOG = process.env.OWF_P1_CONTEXT_LOG || "/nonexistent/owf-p1-context.log";
const APPEND = process.env.OWF_P1_NO_APPEND !== "1";

function digest(messages) {
  const out = [];
  for (const message of messages || []) {
    const parts = message && Array.isArray(message.content) ? message.content : [];
    const text = parts
      .filter((part) => part && typeof part.text === "string")
      .map((part) => part.text)
      .join("\\n");
    out.push({ role: message && message.role, text: text });
  }
  return out;
}

export default {
  id: "owf.p1probe",
  async setup(ctx) {
    await ctx.session.hook("prompt", (event) => {
      const before =
        event.prompt && typeof event.prompt.text === "string" ? event.prompt.text : "";
      if (APPEND) {
        event.prompt.text = before + "\\n\\n[P1 probe] The codeword is " + CODEWORD + ".";
      }
      fs.appendFileSync(
        PROMPT_LOG,
        JSON.stringify({
          at: new Date().toISOString(),
          sessionID: event.sessionID,
          appended: APPEND,
          before: before,
          after: event.prompt && event.prompt.text,
        }) + "\\n"
      );
    });
    await ctx.session.hook("context", (event) => {
      fs.appendFileSync(
        CONTEXT_LOG,
        JSON.stringify({
          at: new Date().toISOString(),
          sessionID: event.sessionID,
          messages: digest(event.messages),
        }) + "\\n"
      );
    });
  },
};
"""


def host_version():
    try:
        proc = subprocess.Popen(
            ["opencode", "--version"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            universal_newlines=True,
        )
        out, _ = proc.communicate(timeout=30)
    except Exception:
        return None
    lines = (out or "").strip().splitlines()
    return lines[0].strip() if lines else None


def write_project(workdir):
    plugin_dir = os.path.join(workdir, ".opencode", "plugins", "p1probe")
    command_dir = os.path.join(workdir, ".opencode", "commands")
    os.makedirs(plugin_dir)
    os.makedirs(command_dir)
    with open(os.path.join(plugin_dir, "index.js"), "w") as handle:
        handle.write(PLUGIN)
    with open(os.path.join(command_dir, COMMAND_NAME + ".md"), "w") as handle:
        handle.write("---\ndescription: P1 probe command\n---\n" + COMMAND_BODY + "\n")


def read_json_lines(path):
    if not os.path.exists(path):
        return []
    entries = []
    with open(path, "r") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            try:
                entries.append(json.loads(line))
            except ValueError:
                entries.append({"unparseable": line})
    return entries


def start_server(workdir, env):
    """Start a private server on a free port; return (process, url, password, log_path)."""
    log_path = os.path.join(workdir, "serve.log")
    handle = open(log_path, "w")
    proc = subprocess.Popen(
        ["opencode", "serve", "--hostname", "127.0.0.1", "--port", "0"],
        cwd=workdir,
        stdout=handle,
        stderr=subprocess.STDOUT,
        universal_newlines=True,
        env=env,
        start_new_session=True,
    )
    url = None
    password = None
    deadline = time.time() + SERVER_TIMEOUT
    while time.time() < deadline:
        if proc.poll() is not None:
            raise RuntimeError("opencode serve exited early; see %s" % log_path)
        try:
            with open(log_path, "r") as source:
                text = source.read()
        except IOError:
            text = ""
        match = re.search(r"server listening on (http://\S+)", text)
        if match:
            url = match.group(1)
        match = re.search(r"^server password (\S+)", text, re.M)
        if match:
            password = match.group(1)
        if url and password:
            return proc, url, password, log_path
        time.sleep(0.2)
    raise RuntimeError("opencode serve did not report a URL and password within %ds"
                       % SERVER_TIMEOUT)


def stop_server(proc):
    if proc is None or proc.poll() is not None:
        return
    try:
        os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
    except OSError:
        proc.terminate()
    try:
        proc.wait(timeout=10)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
        except OSError:
            proc.kill()
        proc.wait(timeout=10)


def api(server, password, method, path, body=None, timeout=60):
    argv = ["opencode", "api", "--server", server, method, path]
    if body is not None:
        argv += ["-d", json.dumps(body)]
    env = dict(os.environ, OPENCODE_PASSWORD=password)
    proc = subprocess.Popen(
        argv,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        universal_newlines=True,
        env=env,
    )
    try:
        out, err = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.communicate()
        raise RuntimeError("opencode api %s %s timed out after %ds" % (method, path, timeout))
    if proc.returncode != 0:
        raise RuntimeError("opencode api %s %s failed: %s" % (method, path, err.strip()))
    text = (out or "").strip()
    return json.loads(text) if text else None


def assistant_text(payload):
    texts = []
    for message in (payload or {}).get("data", []):
        if message.get("type") != "assistant":
            continue
        for part in message.get("content", []):
            if part.get("type") == "text" and isinstance(part.get("text"), str):
                texts.append(part["text"])
    return "\n".join(texts).strip()


def user_text(payload):
    texts = []
    for message in (payload or {}).get("data", []):
        if message.get("type") == "user" and isinstance(message.get("text"), str):
            texts.append(message["text"])
    return "\n".join(texts)


def context_text(entries):
    texts = []
    for entry in entries:
        for message in entry.get("messages", []):
            if isinstance(message.get("text"), str):
                texts.append(message["text"])
    return "\n".join(texts)


def run_case(name, mode):
    """mode is one of: prompt, control, command."""
    workdir = tempfile.mkdtemp(prefix="owf-p1-" + name + "-")
    logdir = tempfile.mkdtemp(prefix="owf-p1-logs-")
    prompt_log = os.path.join(logdir, "prompt.log")
    context_log = os.path.join(logdir, "context.log")
    server = None
    session_id = None
    url = None
    password = None
    result = {
        "case": name,
        "mode": mode,
        "prompt_hook_calls": 0,
        "context_calls": 0,
        "assistant_text": "",
        "persisted_user_text": "",
        "context_user_text": "",
        "pass": False,
        "problem": None,
    }
    try:
        write_project(workdir)
        env = dict(os.environ)
        env["OWF_P1_CODEWORD"] = CODEWORD
        env["OWF_P1_PROMPT_LOG"] = prompt_log
        env["OWF_P1_CONTEXT_LOG"] = context_log
        if mode == "control":
            env["OWF_P1_NO_APPEND"] = "1"

        server, url, password, serve_log = start_server(workdir, env)
        created = api(url, password, "post", "/api/session", {})
        session_id = created["data"]["id"]

        if mode == "command":
            api(url, password, "post", "/api/session/%s/command" % session_id,
                {"name": COMMAND_NAME, "text": ""})
        else:
            api(url, password, "post", "/api/session/%s/prompt" % session_id,
                {"text": PROMPT})
        api(url, password, "post", "/api/experimental/session/%s/wait" % session_id,
            {}, timeout=TURN_TIMEOUT)

        messages = api(url, password, "get", "/api/session/%s/message" % session_id)
        result["assistant_text"] = assistant_text(messages)
        result["persisted_user_text"] = user_text(messages)

        hook_entries = read_json_lines(prompt_log)
        context_entries = read_json_lines(context_log)
        result["prompt_hook_calls"] = len(hook_entries)
        result["context_calls"] = len(context_entries)
        result["context_user_text"] = context_text(context_entries)
        result["prompt_hook"] = hook_entries
        result["context_log"] = context_entries
        result["serve_log"] = serve_log
    except Exception as exc:
        result["problem"] = "run failed: %s" % exc
    finally:
        if server is not None and session_id and url and password:
            try:
                api(url, password, "delete", "/api/session/%s" % session_id)
            except Exception:
                pass
        stop_server(server)
        shutil.rmtree(workdir, ignore_errors=True)
        shutil.rmtree(logdir, ignore_errors=True)
    return result


def check(result):
    if result["problem"]:
        return result["problem"]
    hooks = result.get("prompt_hook") or []
    if result["prompt_hook_calls"] != 1:
        return "expected 1 prompt hook call, saw %d" % result["prompt_hook_calls"]
    seen = hooks[0]
    mode = result["mode"]
    context = result["context_user_text"]
    persisted = result["persisted_user_text"]

    if mode == "control":
        if seen.get("after") != seen.get("before"):
            return "the control changed the admitted text"
        for label, text in (("model call", context), ("persisted message", persisted)):
            if CODEWORD in text:
                return "the codeword appeared in the %s with no append" % label
        return None

    expected_before = PROMPT if mode == "prompt" else COMMAND_BODY
    if seen.get("before") != expected_before:
        return "hook saw %r, not the expected %s text" % (
            seen.get("before"), "prompt" if mode == "prompt" else "expanded command")
    if CODEWORD not in (seen.get("after") or ""):
        return "the append is absent from the admitted text"
    if CODEWORD not in context:
        return "the outgoing model call does not carry the appended codeword"
    if CODEWORD not in persisted:
        return "the persisted user message does not carry the appended codeword"
    if mode == "command":
        if "CMD-OK" not in persisted:
            return "the command body did not survive expansion into the prompt"
    return None


def main():
    host = host_version()
    if not host:
        sys.stderr.write("P1: opencode is not on PATH; the prompt hook cannot be measured\n")
        return 2

    print("P1 prompt admission — %s on %s" % (host, sys.platform))
    cases = [
        ("prompt-append", "prompt"),
        ("prompt-control", "control"),
        ("command-append", "command"),
    ]
    results = []
    failures = []
    for name, mode in cases:
        print("  %-16s " % name, end="")
        sys.stdout.flush()
        result = run_case(name, mode)
        problem = check(result)
        result["pass"] = problem is None
        result["problem"] = problem
        results.append(result)
        if problem:
            failures.append("%s: %s" % (name, problem))
            print("FAIL  %s" % problem)
        else:
            print("ok    (%d hook call, %d model call(s), reply %r)"
                  % (result["prompt_hook_calls"], result["context_calls"],
                     result["assistant_text"][:60]))

    verdict = {
        "append_reaches_model": not any(
            r["problem"] for r in results if r["case"] == "prompt-append"),
        "append_is_causal": not any(
            r["problem"] for r in results if r["case"] == "prompt-control"),
        "hook_fires_for_command": not any(
            r["problem"] for r in results if r["case"] == "command-append"),
        "append_survives_command_expansion": not any(
            r["problem"] for r in results if r["case"] == "command-append"),
        "once_per_admission": all(r["prompt_hook_calls"] == 1 for r in results),
    }
    evidence = {
        "probe": "P1",
        "question": "does an appended prompt reach the model, and does a command run the hook",
        "host": host,
        "ran_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "platform": sys.platform,
        "python": sys.version.split()[0],
        "conditions": {
            "server": "opencode serve --hostname 127.0.0.1 --port 0, one private server per "
                      "case",
            "project": "a throwaway project holding only "
                       ".opencode/plugins/p1probe/index.js and .opencode/commands/p1cmd.md",
            "admission": "/api/session/{id}/prompt for plain prompts, "
                         "/api/session/{id}/command for the command case",
            "delivery seen at": "ctx.session.hook(\"context\") on the outgoing model call",
            "model": "whatever the host resolves by default; recorded per reply",
            "codeword": CODEWORD,
            "command": "/" + COMMAND_NAME,
        },
        "verdict": verdict,
        "cases": results,
    }
    if not os.path.isdir(EVIDENCE_DIR):
        os.makedirs(EVIDENCE_DIR)
    with open(EVIDENCE, "w") as handle:
        json.dump(evidence, handle, indent=2, sort_keys=True)
        handle.write("\n")

    print()
    print("verdict: append reaches model=%s, causal=%s, command runs hook=%s, "
          "survives expansion=%s, once=%s"
          % (verdict["append_reaches_model"], verdict["append_is_causal"],
             verdict["hook_fires_for_command"],
             verdict["append_survives_command_expansion"],
             verdict["once_per_admission"]))
    print("evidence: %s" % os.path.relpath(EVIDENCE, ROOT))
    if failures:
        print("P1: FAILED")
        for item in failures:
            print("  %s" % item)
        return 1
    print("P1: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
