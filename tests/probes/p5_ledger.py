#!/usr/bin/env python3
"""P-ledger: does the shipped plugin load, and does it record what the turn did?

5.5 is only real when the host loads `owf/plugin` and the JSONL it writes names the tools
the turn called. The unit rules are tested without a host in tests/ledger.test.mjs; this
probe is the other half, in a throwaway project holding the plugin exactly as it ships.

The host loads the user-scope plugin as well, and two copies with the same id do not both
run: the user-scope copy wins. Run `bash install --user` before this probe when the plugin
source changed, or the old installed copy will write the records. The probe still proves
the shipped files, because install copies them byte for byte.

Checks:
  1. The plugin loads (a prompt hook writes a `turn` record).
  2. A read is recorded with `sight` and its path.
  3. A shell command is recorded with `touch`, exit 0, and the command, not its output.
  4. Every tool record belongs to a turn, and the state stays under the project.
  5. The file content is not copied into the ledger.

Writes `tests/probes/evidence/ledger.json`. Exits 0 only when every check holds.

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

import p1_prompt as harness  # noqa: E402  (the measured server and API helpers)

PLUGIN_DIR = os.path.join(ROOT, "owf", "plugin")
EVIDENCE_DIR = os.path.join(ROOT, "tests", "probes", "evidence")
EVIDENCE = os.path.join(EVIDENCE_DIR, "ledger.json")

PROMPT = (
    "Use the read tool on README.md, then use the shell tool to run this command: "
    "printf LEDGER-OK\nDo not use any other tool. Then reply with the word DONE."
)
README = "# Ledger probe fixture\n\nThis sentence must never appear in the ledger.\n"


def write_project(workdir):
    target = os.path.join(workdir, ".opencode", "plugins", "owf")
    os.makedirs(target)
    for name in ("package.json", "index.js", "ledger.js", "classify.js"):
        shutil.copy(os.path.join(PLUGIN_DIR, name), os.path.join(target, name))
    data = os.path.join(workdir, ".opencode", "skills", "workforce", "data")
    os.makedirs(data)
    shutil.copy(os.path.join(ROOT, "owf", "data", "task-kinds.json"),
                os.path.join(data, "task-kinds.json"))
    with open(os.path.join(workdir, "README.md"), "w") as handle:
        handle.write(README)


def read_records(path):
    records = []
    if not os.path.exists(path):
        return records
    with open(path, "r") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            try:
                records.append(json.loads(line))
            except ValueError:
                records.append({"record": "unparseable", "line": line})
    return records


def run_case():
    workdir = tempfile.mkdtemp(prefix="owf-ledger-")
    server = None
    session_id = None
    url = None
    password = None
    result = {"pass": False, "problem": None, "records": [], "state_dir": None}
    try:
        write_project(workdir)
        env = dict(os.environ)
        env["OWF_WORKLIST"] = "off"
        server, url, password, serve_log = harness.start_server(workdir, env)
        created = harness.api(url, password, "post", "/api/session", {})
        session_id = created["data"]["id"]
        harness.api(url, password, "post", "/api/session/%s/prompt" % session_id,
                    {"text": PROMPT})
        harness.api(url, password, "post", "/api/experimental/session/%s/wait" % session_id,
                    {}, timeout=240)
        messages = harness.api(url, password, "get", "/api/session/%s/message" % session_id)
        result["assistant_text"] = harness.assistant_text(messages)
        result["serve_log"] = serve_log
        state_dir = os.path.join(workdir, ".opencode", "workforce", "ledger")
        result["state_dir"] = state_dir
        path = os.path.join(state_dir, session_id + ".jsonl")
        result["state_file"] = path
        result["records"] = read_records(path)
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
    return result


def check(result):
    if result["problem"]:
        return result["problem"]
    records = result["records"]
    turns = [r for r in records if r.get("record") == "turn"]
    tools = [r for r in records if r.get("record") == "tool"]
    if len(turns) != 1:
        return "expected one turn record, saw %d" % len(turns)
    turn = turns[0]
    if turn.get("source") != "prompt" or not turn.get("prompt", {}).get("sha256"):
        return "the turn record has no prompt digest"
    ask = turn.get("ask")
    if not isinstance(ask, dict) or ask.get("injected") is not False:
        return "the turn has no ask classification"
    if not ask.get("kinds"):
        return "the ask matched no kind; the prompt was built to match work"
    for hit in ask["kinds"]:
        if not hit.get("kind") or not hit.get("sense"):
            return "an ask hit has no kind or sense"
    if not tools:
        return "no tool records: the plugin did not see execute.after"
    reads = [r for r in tools if r.get("tool") == "read"]
    shells = [r for r in tools if r.get("tool") == "shell"]
    if not reads:
        return "the read was not recorded"
    # THE PATH MAY BE ABSOLUTE. The model is free to call `read` on the project-relative
    # file or on its absolute path; the ledger records the path it was given. Demanding the
    # literal "README.md" failed a correct turn whose read used `/tmp/.../README.md`
    # (measured 2026-12-12, two live runs), so the basename is what is checked.
    if not any("sight" in (r.get("senses") or []) and
               str(r.get("target") or "").replace("\\", "/").rstrip("/").split("/")[-1]
               == "README.md"
               for r in reads):
        return "no read record carried sight and README.md"
    if not shells:
        return "the shell call was not recorded"
    shell = shells[0]
    if "touch" not in (shell.get("senses") or []):
        return "the shell record did not open touch"
    if shell.get("exit") != 0:
        return "the shell record did not carry exit 0 (got %r)" % shell.get("exit")
    for record in tools:
        if not record.get("turn"):
            return "a tool record has no turn number"
        if record.get("sessionID") != turn.get("sessionID"):
            return "a tool record names another session"
    text = json.dumps(records)
    if "This sentence must never appear" in text:
        return "the ledger copied file content"
    for record in tools:
        for forbidden in ("result", "output", "error", "content", "text"):
            if forbidden in record:
                return "a tool record carries %r, not just its digest" % forbidden
    return None


def main():
    host = harness.host_version()
    if not host:
        sys.stderr.write("ledger probe: opencode is not on PATH\n")
        return 2

    print("ledger: %s on %s" % (host, sys.platform))
    result = run_case()
    problem = check(result)
    result["pass"] = problem is None
    result["problem"] = problem

    turns = [r for r in result["records"] if r.get("record") == "turn"]
    tools = [r for r in result["records"] if r.get("record") == "tool"]
    evidence = {
        "probe": "ledger",
        "question": "does the shipped plugin record the turn's tool calls",
        "host": host,
        "ran_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "platform": sys.platform,
        "python": sys.version.split()[0],
        "conditions": {
            "server": "opencode serve --hostname 127.0.0.1 --port 0, one private server",
            "project": "a throwaway project holding owf/plugin copied verbatim",
            "state": "<project>/.opencode/workforce/ledger/<sessionID>.jsonl",
            "prompt": "one read of README.md, one shell printing LEDGER-OK",
        },
        "verdict": {
            "plugin_loaded": bool(turns),
            "turn_recorded": len(turns) == 1,
            "sight_recorded": any("sight" in (r.get("senses") or []) for r in tools),
            "touch_recorded": any("touch" in (r.get("senses") or []) for r in tools),
            "exit_recorded": any(r.get("exit") is not None for r in tools),
            "no_content_copied": problem != "the ledger copied file content",
        },
        "turns": turns,
        "tools": tools,
        "pass": result["pass"],
        "problem": problem,
    }
    if not os.path.isdir(EVIDENCE_DIR):
        os.makedirs(EVIDENCE_DIR)
    with open(EVIDENCE, "w") as handle:
        json.dump(evidence, handle, indent=2, sort_keys=True)
        handle.write("\n")

    print("  turns=%d tools=%d senses=%s"
          % (len(turns), len(tools),
             ",".join(sorted(set(s for r in tools for s in (r.get("senses") or []))))))
    print("  reply: %r" % (result.get("assistant_text") or "")[:80])
    print("evidence: %s" % os.path.relpath(EVIDENCE, ROOT))
    if problem:
        print("ledger: FAILED  %s" % problem)
        return 1
    print("ledger: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
