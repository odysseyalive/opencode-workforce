#!/usr/bin/env python3
"""P20: a tool result mutated in `execute.after` reaches the model's next request.

This is the host fact the work list's display rides. F33 measured that an instruction
entry put mid-turn does not reach the same turn's later requests; the docs say the
`execute.after` result is mutable and is what the model reads next
(`/docs/build/plugins/server`). The probe:

  * observers one tool call and appends a marker to `event.result.output`,
  * the model makes one read and replies,
  * the persisted session history must carry the marker inside a tool result.

Deterministic: it reads the transcript the host stored, not the model's compliance.

Writes `tests/probes/evidence/p20_tool_result.json`. Exits 2 when `opencode` is not on PATH.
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
EVIDENCE = os.path.join(EVIDENCE_DIR, "p20_tool_result.json")
MARKER = "P20 TOOL RESULT MARKER"
PROMPT = "Read the file README.md with the read tool, then reply DONE."

OBSERVER = (
    "    if (process.env.OWF_P20_MARKER) {\n"
    "      await ctx.tool.hook(\"execute.after\", (event) => {\n"
    "        try {\n"
    "          if (String(event.tool || \"\").toLowerCase() !== \"read\") return;\n"
    "          const r = event.result && typeof event.result === \"object\"\n"
    "            ? event.result : {};\n"
    "          const out = r.output;\n"
    "          if (out && typeof out === \"object\" && typeof out.content === \"string\") {\n"
    "            out.content = out.content + \"\\n\\n\" + process.env.OWF_P20_MARKER;\n"
    "          } else if (out && typeof out === \"object\" && Array.isArray(out.content)) {\n"
    "            out.content.push({ type: \"text\", text: process.env.OWF_P20_MARKER });\n"
    "          } else if (typeof r.output === \"string\") {\n"
    "            r.output = r.output + \"\\n\\n\" + process.env.OWF_P20_MARKER;\n"
    "          }\n"
    "          event.result = r;\n"
    "        } catch (error) {\n"
    "          // no result, no probe\n"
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
        sys.stderr.write("P20: opencode is not on PATH\n")
        return 2

    workdir = tempfile.mkdtemp(prefix="owf-p20-")
    logdir = tempfile.mkdtemp(prefix="owf-p20-logs-")
    server = None
    problem = None
    messages = []
    text = ""
    try:
        plugin = os.path.join(workdir, ".opencode", "plugins", "owf")
        shutil.copytree(os.path.join(ROOT, "owf", "plugin"), plugin)
        index = os.path.join(plugin, "index.js")
        with open(index) as handle:
            source = handle.read()
        marker = "async setup(ctx) {\n"
        if marker not in source:
            raise RuntimeError("p20: setup marker not found")
        write(index, source.replace(marker, marker + OBSERVER, 1))
        write(os.path.join(workdir, "README.md"), "# P20 tool result fixture\n")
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
        env["OWF_P20_MARKER"] = MARKER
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
        text = json.dumps(messages)
        if not text:
            problem = "no messages; server log: %s" % serve_log
    except Exception as exc:
        problem = "run failed: %s" % exc
    finally:
        harness.stop_server(server)
        shutil.rmtree(workdir, ignore_errors=True)
        shutil.rmtree(logdir, ignore_errors=True)

    in_result = MARKER in text
    # The marker must sit in a tool part, not in the assistant's own words.
    in_tool = False
    def walk(node):
        global in_tool
        if isinstance(node, dict):
            if node.get("type") == "tool" and MARKER in json.dumps(node):
                in_tool = True
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)
    walk(messages)

    checks = {
        "the_marker_reached_the_transcript": in_result,
        "it_sits_in_a_tool_result": in_tool,
        "the_user_message_is_unchanged":
            json.dumps(messages).count(PROMPT) >= 1,
    }
    payload = {
        "probe": "P20 mutable tool result",
        "host": host,
        "measured_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "marker": MARKER,
        "prompt": PROMPT,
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
