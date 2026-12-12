#!/usr/bin/env python3
"""P19: an instruction entry put during a tool call reaches the next request, same turn.

The work list's display rests on this. DOCUMENTED says an entry renders "at the next step
boundary" (`owf/platform.md`); 5.10 needs that to mean the next model request inside the
turn, not the next prompt. The probe separates the host fact from model compliance:

  * a probe entry is put from `tool.execute.after`, keyed and unique,
  * the model makes one tool call (a read) and replies,
  * a LATER system prompt of the same session, after the first request, must carry it.

Model compliance is not part of the check. Whether the session then prints the list is the
rendering sample F32 already records, and its own probe.

Writes `tests/probes/evidence/p19_midturn_entry.json`. Exits 2 when `opencode` is not on PATH.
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
EVIDENCE = os.path.join(EVIDENCE_DIR, "p19_midturn_entry.json")
MARKER = "P19 MIDTURN ENTRY"
PROMPT = "Read the file README.md with the read tool, then reply with its first line."

OBSERVER = (
    "    if (process.env.OWF_P19_SYSTEM) {\n"
    "      let n = 0;\n"
    "      let put = false;\n"
    "      await ctx.session.hook(\"context\", (event) => {\n"
    "        try {\n"
    "          n += 1;\n"
    "          const system = typeof event.system === \"string\"\n"
    "            ? event.system : JSON.stringify(event.system || \"\");\n"
    "          fs.appendFileSync(process.env.OWF_P19_SYSTEM,\n"
    "            JSON.stringify({ sessionID: event.sessionID, n: n,\n"
    "              hasMarker: system.indexOf(process.env.OWF_P19_MARKER || \"\") !== -1,\n"
    "              chars: system.length }) + \"\\n\");\n"
    "        } catch (error) {\n"
    "          // no file, no probe\n"
    "        }\n"
    "      });\n"
    "      await ctx.tool.hook(\"execute.after\", async (event) => {\n"
    "        try {\n"
    "          if (put) return;\n"
    "          put = true;\n"
    "          await ctx.session.instructions.entry.put({ sessionID: event.sessionID,\n"
    "            key: \"owf.p19.probe\", value: process.env.OWF_P19_MARKER });\n"
    "          fs.appendFileSync(process.env.OWF_P19_SYSTEM + \".tools\",\n"
    "            JSON.stringify({ sessionID: event.sessionID, tool: event.tool,\n"
    "              status: event.status || null }) + \"\\n\");\n"
    "        } catch (error) {\n"
    "          // a refused entry is the probe's answer, not a crash\n"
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
        sys.stderr.write("P19: opencode is not on PATH\n")
        return 2

    workdir = tempfile.mkdtemp(prefix="owf-p19-")
    logdir = tempfile.mkdtemp(prefix="owf-p19-logs-")
    server = None
    problem = None
    contexts = []
    tools = []
    user_text = ""
    assistant = ""
    try:
        plugin = os.path.join(workdir, ".opencode", "plugins", "owf")
        shutil.copytree(os.path.join(ROOT, "owf", "plugin"), plugin)
        index = os.path.join(plugin, "index.js")
        with open(index) as handle:
            source = handle.read()
        marker = "async setup(ctx) {\n"
        if marker not in source:
            raise RuntimeError("p19: setup marker not found")
        write(index, source.replace(marker, marker + OBSERVER, 1))
        write(os.path.join(workdir, "README.md"), "# P19 mid-turn entry fixture\n")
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
        env["OWF_P19_SYSTEM"] = os.path.join(logdir, "system.jsonl")
        env["OWF_P19_MARKER"] = MARKER
        env["XDG_CONFIG_HOME"] = os.path.join(logdir, "config")
        server, url, password, serve_log = harness.start_server(workdir, env)
        created = harness.api(url, password, "post", "/api/session", {})
        session_id = created["data"]["id"]
        harness.api(url, password, "post", "/api/session/%s/prompt" % session_id,
                    {"text": PROMPT})
        harness.api(url, password, "post",
                    "/api/experimental/session/%s/wait" % session_id, {}, timeout=180)
        time.sleep(1)
        messages = harness.api(url, password, "get",
                               "/api/session/%s/message" % session_id)
        user_text = harness.user_text(messages)
        assistant = harness.assistant_text(messages)
        for suffix, bucket in ((env["OWF_P19_SYSTEM"], contexts),
                               (env["OWF_P19_SYSTEM"] + ".tools", tools)):
            try:
                with open(suffix) as handle:
                    for line in handle:
                        line = line.strip()
                        if not line:
                            continue
                        record = json.loads(line)
                        if record.get("sessionID") in (None, session_id):
                            bucket.append(record)
            except (IOError, ValueError):
                pass
        if not assistant:
            problem = "no assistant reply; server log: %s" % serve_log
    except Exception as exc:
        problem = "run failed: %s" % exc
    finally:
        harness.stop_server(server)
        shutil.rmtree(workdir, ignore_errors=True)
        shutil.rmtree(logdir, ignore_errors=True)

    first_with = next((c for c in contexts if c.get("hasMarker")), None)
    checks = {
        # The entry was put from inside a tool call, not from the prompt hook.
        "a_tool_call_ran": bool(tools),
        # Delivery: a request followed the tool call and carried the entry.
        "the_entry_reached_a_later_request": first_with is not None,
        # Same turn: the first request of the turn did not carry it, and the carrying
        # request came after it. A display that only reached the next prompt would fail.
        "it_arrived_within_the_turn":
            bool(contexts) and not contexts[0].get("hasMarker") and
            len([c for c in contexts if c.get("n", 0) > contexts[0].get("n", 0)]) > 0,
        "the_user_message_is_unchanged": user_text.strip() == PROMPT.strip(),
    }
    payload = {
        "probe": "P19 mid-turn instruction entry",
        "host": host,
        "measured_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "marker": MARKER,
        "prompt": PROMPT,
        "tool_calls": tools,
        "contexts": contexts,
        "user_text": user_text[-400:],
        "assistant": assistant[-800:],
        "checks": checks,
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
