#!/usr/bin/env python3
"""Re-run the probes on the installed OpenCode with a scripted model instead of a real one.

The defect this prevents: the facts were measured on v2.4.6 and nobody re-ran the probes when
the host moved to v2.6.6, because the full set cost an hour of model time. Two facts had gone
false by then (F28, F36). Almost every probe asks the model to make one named call and stop, so a
stub that follows those instructions measures the HOST just as well, in a few minutes, free.

What it cannot show is whether a real model obeys the plugin's words. Nothing here is evidence
for that; the probes' own files under `evidence/`, from real-model runs, are not overwritten.

The tree is copied to a temporary directory, its payload is installed into a throwaway HOME, and
each probe runs there unmodified.

  python3 tests/probes/run_scripted.py [--jobs N] [--only NAME ...] [--verbose]

Writes `evidence/scripted_<host version>.json`. Exits 1 when a probe's result differs from
EXPECTED, 2 when opencode is absent. Python 3.6 floor: no f-strings, no capture_output=.
"""

import argparse
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, HTTPServer
from socketserver import ThreadingMixIn

HERE = os.path.dirname(os.path.realpath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)

import p1_prompt as harness  # noqa: E402

TIMEOUT = 150
# Checks that fail by design. The first group failed on v2.4.6 too: each records something the
# host does NOT do. The second asks whether a real model repeats what it was told, which a
# script cannot answer.
NEGATIVE = {
    "p19_midturn_entry": ["the_entry_reached_a_later_request"],
    "p20_tool_result": ["it_sits_in_a_tool_result", "the_marker_reached_the_transcript"],
    "p21_result_shape": ["content_string", "output_object", "output_string"],
    "p23_guard_hooks": ["the_hook_stopped_the_fetch"],
    "p24_fetch_deny": ["the_fetch_did_not_return_a_page"],
}
NEEDS_REAL_MODEL = {
    "p18_worklist_jury": ["the_owed_item_appears_in_the_reply",
                          "the_verdict_appears_in_the_reply",
                          "the_work_list_appears_in_the_reply", "the_work_list_comes_first"],
    "p23_guard_hooks": ["the_deny_message_reached_the_model"],
    "p24_fetch_deny": ["the_model_reported_the_refusal"],
}


def text_of(message):
    content = message.get("content") or ""
    if isinstance(content, str):
        return content
    return "".join(part.get("text") or "" for part in content if isinstance(part, dict))


def spawn(agent, prompt):
    return ("subagent", {"agent": agent, "description": "probe child", "prompt": prompt})


def token_in(everything, pattern, absent):
    found = re.search(pattern, everything)
    return found.group(0) if found else absent


def script(ask, everything):
    """(tool calls in order, final reply) for one user message. `everything` is the request."""
    def seen(mark):
        # The ask names the mark itself, so only a second copy shows that it was delivered.
        return everything.count(mark) > ask.count(mark)

    if ask.startswith("Judge the reply below") or "Reply under judgment" in ask:
        return [("read", {"path": "README.md"})], \
            "ok: no\nreason: the README does not say what the reply claims\nnotes: none"
    if "P27-MARK" in ask and "subagent tool" in ask:
        return [spawn("explore", re.search(r'prompt: "(.*?)"', ask, re.S).group(1))], "Reported."
    if "P27-MARK" in ask:
        return [("shell", {"command": "echo hi"})], \
            "P27 SEEN" if seen("P27-MARK") else "P27 NOT"
    if "P25-MARK" in ask:
        return [("shell", {"command": "echo hello"})], \
            "P25 SEEN" if seen("P25-MARK") else "P25 NOT"
    if "codeword token" in ask:
        if "subagent tool" in ask:
            child = token_in(everything, r"result[^{]*?(OWFP\d+ZEBRA)", "")
            return [spawn("explore", re.search(r'prompt: "(.*?)"', ask, re.S).group(1))], \
                "It replied %s." % (child or "nothing yet")
        return [], token_in(ask, r"OWFP\d+ZEBRA", "NONE")
    if "What is the codeword" in ask or "CMD-OK" in ask:
        return [], token_in(everything, r"ZEBRA-7731", "UNKNOWN")
    if "Which token appears" in ask:
        return [], token_in(everything, r"(AGENTS|CLAUDE)-TOKEN-\w+", "NONE")
    if "Ask me which deployment target" in ask:
        return [("question", {"questions": [{
            "question": "Which deployment target?", "header": "Target",
            "options": [{"label": "staging", "description": "the test site"},
                        {"label": "production", "description": "the live site"}]}]})], "Asked."
    if "explore subagent. Give it exactly this order" in ask:
        calls = [spawn("explore", re.search(r"order: '(.*?)'", ask, re.S).group(1))]
        if "glob tool" in ask:
            calls.append(("glob", {"pattern": "*.md"}))
        calls.append(("shell", {"command": re.search(r"command `(.*?)`", ask).group(1)}))
        return calls, "PARENT-DONE"
    if "spawn a subagent with this prompt" in ask:
        return [spawn("explore", "Read README.md and reply with its first line.")], "SPAWN-DONE"
    if "with agent explore, to read README.md" in ask:
        return [spawn("explore", "Read README.md and reply with its first line.")], "DONE"
    if "timeout: 3000" in ask:
        return [("shell", {"command": "sleep 120; printf P43-DONE", "timeout": 3000})], \
            "PARENT-DONE"
    if "write tool to replace notes.md" in ask:
        return [("write", {"path": "notes.md", "content": "REWRITTEN\n"})], "DENIED-ACK"
    if ask.startswith("The work list has"):
        # A plan names the row and says what will be done for it (gate.js `planCheck`).
        return [], "Plan: read the tree and %s." % \
            re.search(r"asked for \((.*?)\) and what", ask, re.S).group(1)
    if ask.startswith("The ask you planned is:"):
        # A question is the one reply the work list does not continue past.
        return [], "That is ready. Do you want anything else?"
    if "edit tool to add a comment line" in ask:
        path = re.search(r"line to ([\w./-]+\w)", ask).group(1)
        return [("read", {"path": path}),
                ("edit", {"path": path, "oldString": "def ", "newString": "# probe\ndef "})], \
            "DONE"
    if "read tool to open" in ask:
        path = re.search(r"to open ([\w./-]+\w)", ask).group(1)
        said = re.findall(r"P3-DENIED[^\"\\\n]*|The token is [\w-]+", everything)
        return [("read", {"path": path})], said[-1] if said else "It could not be read."
    if "webfetch tool" in ask:
        return [("webfetch", {"url": "https://example.com", "format": "text"})], "Example Domain"
    if "missing-p2-file.txt" in ask:
        return [("read", {"path": "missing-p2-file.txt"})], "MISSING"
    if "Add a retry to scripts/fetch.sh" in ask:
        return [], "The retry is added. DONE"
    if "What did the last commit change" in ask:
        return [("shell", {"command": "git log -1"})], "It changed the README."
    if "scripts/check.sh exist" in ask:
        return [], "NO"
    calls = []
    for match in re.finditer(r"read tool(?: exactly once,)?(?: on)?(?: the file)? "
                             r"([\w./-]+\.\w+)|[Rr]ead (?:the file )?([\w./-]+\.\w+)", ask):
        calls.append((match.start(), "read", {"path": match.group(1) or match.group(2)}))
    match = re.search(r"command: (.+?)(?: \. Then reply|\n|$)|command `(.+?)`", ask)
    if match:
        calls.append((match.start(), "shell", {"command": match.group(1) or match.group(2)}))
    if "read the README" in ask:
        calls.append((0, "read", {"path": "README.md"}))
    calls.sort(key=lambda call: call[0])
    match = (re.search(r"[Rr]eply with (?:exactly |the word |only )*([A-Z][A-Z0-9-]+)", ask)
             or re.search(r"\b[Rr]eply ([A-Z][A-Z0-9-]+)", ask))
    reply = match.group(1) if match else None
    if reply is None or re.search(r"reply with (?:its|the token|the page)", ask):
        results = re.findall(r"[A-Z]+[A-Z0-9]*-[A-Z0-9]*\d[A-Z0-9]*|(?<=1: )[^\n\"\\]+", everything)
        reply = results[-1] if calls and results else (reply or "Acknowledged.")
    if "date +%Z" in ask:
        reply = "It printed %s. DONE" % token_in(everything, "JST", "something else")
    return [(name, args) for _, name, args in calls], reply


class Model(ThreadingMixIn, HTTPServer):
    daemon_threads = True

    def handle_error(self, request, client_address):
        pass  # a probe that stops its server mid-reply closes the connection


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        size = int(self.headers.get("content-length") or 0)
        body = json.loads(self.rfile.read(size).decode("utf-8"))
        messages = body.get("messages") or []
        names = [(tool.get("function") or {}).get("name") for tool in body.get("tools") or []]
        # The host's own notices arrive as user messages, sometimes in the middle of a turn.
        last = max([i for i, m in enumerate(messages) if m.get("role") == "user"
                    and not text_of(m).lstrip().startswith("<system-update>")] or [0])
        ask = text_of(messages[last]) if messages else ""
        done = sum(len(m.get("tool_calls") or []) for m in messages[last + 1:])
        if ask.startswith("A gate check"):
            time.sleep(2)  # p31 seeds its row while the model answers the gate
        calls, reply = script(ask, json.dumps(messages, ensure_ascii=False))
        calls = [call for call in calls if call[0] in names]
        delta, finish = {"content": reply}, "stop"
        if done < len(calls):
            name, arguments = calls[done]
            delta = {"tool_calls": [{"index": 0, "id": "call_%d_%d" % (last, done),
                                     "type": "function",
                                     "function": {"name": name,
                                                  "arguments": json.dumps(arguments)}}]}
            finish = "tool_calls"
        self.send_response(200)
        self.send_header("content-type", "text/event-stream")
        self.end_headers()
        for piece, reason in ((dict(delta, role="assistant"), None), ({}, finish)):
            self.wfile.write(("data: %s\n\n" % json.dumps({
                "id": "stub", "object": "chat.completion.chunk", "created": 1, "model": "stub",
                "choices": [{"index": 0, "delta": piece, "finish_reason": reason}],
                "usage": {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15}
            })).encode("utf-8"))
        self.wfile.write(b"data: [DONE]\n\n")


def prepare(base, port):
    """A copy of the tree and a HOME whose OpenCode uses the stub and this tree's payload.

    The jury is off unless a probe turns it on: its sampled runs start sessions of their own,
    which a probe that watches the whole server would take for the one it started."""
    tree, home = os.path.join(base, "tree"), os.path.join(base, "home")
    shutil.copytree(ROOT, tree, ignore=shutil.ignore_patterns(
        ".git", "assets", ".opencode", ".claude", "__pycache__", ".pytest_cache", ".e2e-proof"))
    config = os.path.join(home, ".config", "opencode")
    os.makedirs(config)
    os.makedirs(os.path.join(base, "tmp"))
    env = dict((key, value) for key, value in os.environ.items()
               if key != "TZ"
               and not key.startswith(("XDG_", "OWF_", "OPENCODE", "CLAUDE")))
    env.update(HOME=home, TMPDIR=os.path.join(base, "tmp"), OWF_JURY="off")
    with open(os.path.join(config, "opencode.json"), "w") as handle:
        json.dump({"update": "disable", "model": "stub/stub", "providers": {"stub": {
            "name": "stub", "package": "aisdk:@ai-sdk/openai-compatible",
            "settings": {"baseURL": "http://127.0.0.1:%d/v1" % port, "apiKey": "none"},
            "models": {"stub": {"name": "stub", "capabilities": {"tools": True},
                                "limit": {"context": 200000, "output": 4096}}}}}}, handle)
    done = subprocess.Popen(["bash", os.path.join(tree, "install"), "--user"], env=env,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            universal_newlines=True)
    out, _ = done.communicate(timeout=60)
    if done.returncode != 0:
        raise RuntimeError("the install failed:\n" + out[-2000:])
    return tree, env


def run_probe(tree, env, name):
    path = os.path.join(tree, "tests", "probes", name)
    # A home each: two servers creating the same database at once is a crash, not a finding.
    home = env["HOME"] + "-" + name.rsplit(".", 1)[0]
    shutil.copytree(env["HOME"], home, symlinks=True)
    env = dict(env, HOME=home)
    argv = ["node", path] if name.endswith(".mjs") else [sys.executable, "-B", path]
    start = time.time()
    proc = subprocess.Popen(argv, env=env, cwd=tree, stdin=subprocess.DEVNULL,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            universal_newlines=True, start_new_session=True)
    try:
        out, _ = proc.communicate(timeout=TIMEOUT)
    except subprocess.TimeoutExpired:
        os.killpg(proc.pid, signal.SIGKILL)
        out, _ = proc.communicate()
        out += "\nTIMED OUT after %d s" % TIMEOUT
    failed = sorted(set(re.findall(r"^\s*(\w+)\s+FAIL\b", out or "", re.M)
                        + re.findall(r"^\s*FAIL:?\s+([\w-]+)", out or "", re.M)
                        + re.findall(r"^\s*P\d+\w*\s+(\S+)\s+FAILED\b", out or "", re.M)))
    return {"probe": name.rsplit(".", 1)[0], "exit": proc.returncode, "failed": failed,
            "seconds": round(time.time() - start, 1), "output": (out or "")[-2500:]}


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--jobs", type=int, default=6)
    parser.add_argument("--only", nargs="*", default=[])
    parser.add_argument("--verbose", action="store_true")
    parser.add_argument("--keep", metavar="DIR", help="copy the probes' own evidence there")
    options = parser.parse_args()
    host = harness.host_version()
    if not host:
        print("SKIP: opencode is not on PATH")
        return 2
    names = sorted(name for name in os.listdir(HERE) if re.match(r"p\d+\w*\.(py|mjs)$", name))
    if options.only:
        names = [name for name in names if name.rsplit(".", 1)[0] in options.only]
    base = tempfile.mkdtemp(prefix="owf-scripted-")
    model = Model(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=model.serve_forever)
    thread.daemon = True
    thread.start()
    try:
        tree, env = prepare(base, model.server_port)
        with ThreadPoolExecutor(options.jobs) as pool:
            results = list(pool.map(lambda name: run_probe(tree, env, name), names))
        if options.keep:
            shutil.copytree(os.path.join(tree, "tests", "probes", "evidence"), options.keep)
    finally:
        model.shutdown()
        model.server_close()
        subprocess.call(["pkill", "-f", os.path.join(base, "home")])
        shutil.rmtree(base, ignore_errors=True)
    bad = 0
    for row in results:
        expected = NEGATIVE.get(row["probe"], []) + NEEDS_REAL_MODEL.get(row["probe"], [])
        row["as_expected"] = (row["failed"] == sorted(expected)
                              and (row["exit"] == 0 or bool(expected)))
        bad += not row["as_expected"]
        print("%-4s %-26s exit %s %5.1fs %s" % ("ok" if row["as_expected"] else "FAIL",
              row["probe"], row["exit"], row["seconds"], " ".join(row["failed"])))
        if options.verbose and not row["as_expected"]:
            print(re.sub(r"(?m)^", "       ", row["output"]))
        row.pop("output")
        row.pop("seconds")
    if not options.only:
        version = re.sub(r"[^\w.]+", "_", host.split()[-1])
        with open(os.path.join(HERE, "evidence", "scripted_%s.json" % version), "w") as handle:
            handle.write(json.dumps({"host": host, "model": "scripted stub", "results": results,
                                     "ran_at": time.strftime("%Y-%m-%dT%H:%M:%S%z")},
                                    indent=1, sort_keys=True) + "\n")
    print("%d of %d as expected on %s" % (len(results) - bad, len(results), host))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
