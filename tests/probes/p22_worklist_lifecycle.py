#!/usr/bin/env python3
"""P22: the work list's lifecycle through a real session.

Confirms four capabilities end to end, with the model only asked to reply:

  * this session's earlier open work reaches the outgoing system prompt, under the source's
    heading (`STILL OPEN FROM EARLIER MESSAGES`) and in the source's `status  ask` shape,
  * the message's checklist file is seeded, with the carried rows inside it,
  * the project index (`issues/index.json`) lists this session's open issue,
  * the user's text is byte-identical: the list is context, never the user's words.

Writes `tests/probes/evidence/p22_worklist_lifecycle.json`. Exits 2 without opencode.
Python 3.6 floor: no f-strings, no capture_output=, no text=.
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
EVIDENCE = os.path.join(EVIDENCE_DIR, "p22_worklist_lifecycle.json")
PROMPT = "Please read the README file and reply with one sentence about what it says."
EARLIER = "finish the earlier task"
HEADING = "STILL OPEN FROM EARLIER MESSAGES"

OBSERVER = (
    "    if (process.env.OWF_P22_SYSTEM) {\n"
    "      await ctx.session.hook(\"context\", (event) => {\n"
    "        try {\n"
    "          const system = typeof event.system === \"string\"\n"
    "            ? event.system : JSON.stringify(event.system || \"\");\n"
    "          fs.appendFileSync(process.env.OWF_P22_SYSTEM,\n"
    "            JSON.stringify({ sessionID: event.sessionID,\n"
    "              hasHeading: system.indexOf(\"STILL OPEN FROM EARLIER MESSAGES\") !== -1,\n"
    "              hasEarlier: system.indexOf(process.env.OWF_P22_EARLIER || \"\") !== -1,\n"
    "              chars: system.length }) + \"\\n\");\n"
    "        } catch (error) {\n"
    "          // no file, no probe\n"
    "        }\n"
    "      });\n"
    "    }\n")


def write(path, text):
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    with open(path, "w") as handle:
        handle.write(text)


def main():
    host = harness.host_version()
    if not host:
        sys.stderr.write("P22: opencode is not on PATH\n")
        return 2

    workdir = tempfile.mkdtemp(prefix="owf-p22-")
    logdir = tempfile.mkdtemp(prefix="owf-p22-logs-")
    server = None
    problem = None
    contexts = []
    user_text = ""
    assistant = ""
    asks_file = {}
    asks_dir = []
    ledger_file = {}
    index = {}
    asks_path = ""
    asks_dir = []
    ledger_file = {}
    serve_tail = ""
    try:
        plugin = os.path.join(workdir, ".opencode", "plugins", "owf")
        shutil.copytree(os.path.join(ROOT, "owf", "plugin"), plugin)
        index_js = os.path.join(plugin, "index.js")
        with open(index_js) as handle:
            source = handle.read()
        marker = "async setup(ctx) {\n"
        if marker not in source:
            raise RuntimeError("p22: setup marker not found")
        write(index_js, source.replace(marker, marker + OBSERVER, 1))
        write(os.path.join(workdir, "README.md"), "# P22 lifecycle fixture\n")
        config = os.path.join(logdir, "config", "opencode")
        os.makedirs(config)
        for name in ("opencode.json", "cli.json"):
            origin = os.path.join(os.path.expanduser("~"), ".config", "opencode", name)
            if os.path.isfile(origin):
                shutil.copy2(origin, os.path.join(config, name))
        env = dict(os.environ)
        env["OWF_TASK_KINDS"] = os.path.join(ROOT, "owf", "data", "task-kinds.json")
        env["OWF_GATE"] = "off"
        env["OWF_JURY"] = "off"
        env["OWF_P22_SYSTEM"] = os.path.join(logdir, "system.jsonl")
        env["OWF_P22_EARLIER"] = EARLIER
        env["XDG_CONFIG_HOME"] = os.path.join(logdir, "config")
        server, url, password, serve_log = harness.start_server(workdir, env)
        created = harness.api(url, password, "post", "/api/session", {})
        session_id = created["data"]["id"]
        state = os.path.join(workdir, ".opencode", "workforce")
        write(os.path.join(state, "issues", session_id + ".json"), json.dumps({
            "version": 1, "session": session_id,
            "issues": [{
                "id": "i1", "prompt": "an earlier ask", "state": "open",
                "title": "earlier task",
                "opened_at": "2026-12-12T00:00:00Z",
                "items": [{"ask": EARLIER, "status": "open"}],
                "agents": [],
            }],
        }, indent=2) + "\n")
        asks_path = os.path.join(state, "asks", session_id + ".i2.json")
        harness.api(url, password, "post", "/api/session/%s/prompt" % session_id,
                    {"text": PROMPT})
        harness.api(url, password, "post",
                    "/api/experimental/session/%s/wait" % session_id, {}, timeout=180)
        time.sleep(1)
        messages = harness.api(url, password, "get",
                               "/api/session/%s/message" % session_id)
        user_text = harness.user_text(messages)
        assistant = harness.assistant_text(messages)
        try:
            with open(env["OWF_P22_SYSTEM"]) as handle:
                for line in handle:
                    line = line.strip()
                    if not line:
                        continue
                    record = json.loads(line)
                    if record.get("sessionID") == session_id:
                        contexts.append(record)
        except (IOError, ValueError):
            pass
        try:
            with open(asks_path) as handle:
                asks_file = json.load(handle)
        except (IOError, ValueError):
            asks_file = {}
        try:
            with open(os.path.join(state, "issues", "index.json")) as handle:
                index = json.load(handle)
        except (IOError, ValueError):
            index = {}
        try:
            with open(os.path.join(state, "issues", session_id + ".json")) as handle:
                ledger_file = json.load(handle)
        except (IOError, ValueError):
            ledger_file = {}
        try:
            asks_dir = sorted(os.listdir(os.path.join(state, "asks")))
        except (IOError, OSError):
            asks_dir = []
        try:
            with open(serve_log) as handle:
                serve_tail = handle.read()[-3000:]
        except (IOError, OSError):
            serve_tail = ""
        if not assistant:
            problem = "no assistant reply; server log: %s" % serve_tail[-800:]
    except Exception as exc:
        problem = "run failed: %s" % exc
    finally:
        harness.stop_server(server)
        shutil.rmtree(workdir, ignore_errors=True)
        shutil.rmtree(logdir, ignore_errors=True)

    carries = [row for row in asks_file.get("carried", []) if row.get("ask") == EARLIER]
    session_row = (index.get("sessions") or {}).get(session_id) or {}
    open_rows = session_row.get("open") or []
    checks = {
        "the_earlier_work_reached_the_prompt":
            any(c.get("hasHeading") for c in contexts),
        "it_named_the_earlier_item":
            any(c.get("hasEarlier") for c in contexts),
        "the_checklist_was_seeded":
            any(name.endswith(".i2.json") for name in asks_dir),
        "the_carried_row_is_in_the_file": bool(carries),
        "the_index_lists_the_open_issue":
            any(row.get("id") == "i1" for row in open_rows),
        "the_user_message_is_unchanged": user_text.strip() == PROMPT.strip(),
    }
    payload = {
        "probe": "P22 work list lifecycle",
        "host": host,
        "measured_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "prompt": PROMPT,
        "contexts": contexts,
        "asks_file": asks_file,
        "asks_dir": asks_dir,
        "ledger_file": ledger_file,
        "index": index,
        "user_text": user_text[-300:],
        "assistant": assistant[-600:],
        "checks": checks,
        "serve_tail": serve_tail,
        "problem": problem,
    }
    if not os.path.isdir(EVIDENCE_DIR):
        os.makedirs(EVIDENCE_DIR)
    with open(EVIDENCE, "w") as handle:
        json.dump(payload, handle, indent=2, sort_keys=True)
        handle.write("\n")
    for name in sorted(checks):
        print("%-42s %s" % (name, "PASS" if checks[name] else "FAIL"))
    if problem:
        print("problem: %s" % problem)
    return 0 if all(checks.values()) and not problem else 1


if __name__ == "__main__":
    sys.exit(main())
