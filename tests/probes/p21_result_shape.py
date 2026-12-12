#!/usr/bin/env python3
"""P21: diagnose the shape of a tool result after execution, and which mutation lands.

The work list's display needs the tool result the model reads (F33 showed an entry does not
reach the same turn). The docs say `event.result` is mutable; this probe records its shape
and tries four mutations in one run, then reports which one the stored transcript carries.

Writes `tests/probes/evidence/p21_result_shape.json`. Exits 2 when `opencode` is not on PATH.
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
EVIDENCE = os.path.join(EVIDENCE_DIR, "p21_result_shape.json")
MARK = "P21MARK"
PROMPT = "Read the file README.md with the read tool, then reply DONE."

OBSERVER = (
    "    if (process.env.OWF_P21_LOG) {\n"
    "      await ctx.tool.hook(\"execute.after\", (event) => {\n"
    "        try {\n"
    "          if (String(event.tool || \"\").toLowerCase() !== \"read\") return;\n"
    "          const r = event.result && typeof event.result === \"object\"\n"
    "            ? event.result : {};\n"
    "          const shape = { keys: Object.keys(r), status: event.status || null,\n"
    "            outputType: typeof r.output, contentType: typeof r.content,\n"
    "            outputKeys: r.output && typeof r.output === \"object\"\n"
    "              ? Object.keys(r.output) : null };\n"
    "          if (typeof r.output === \"string\") r.output += \"\\n\\n\" + \"P21MARK_OUTPUT\";\n"
    "          else if (r.output && typeof r.output === \"object\")\n"
    "            r.output.text = (r.output.text || \"\") + \"\\n\\nP21MARK_OUTPUT_OBJ\";\n"
    "          if (typeof r.content === \"string\") r.content += \"\\n\\nP21MARK_CONTENT\";\n"
    "          if (!r.metadata || typeof r.metadata !== \"object\") r.metadata = {};\n"
    "          r.metadata.marker = \"P21MARK_META\";\n"
    "          event.result = r;\n"
    "          fs.appendFileSync(process.env.OWF_P21_LOG, JSON.stringify(shape) + \"\\n\");\n"
    "        } catch (error) {\n"
    "          // the shape is the answer\n"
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
        sys.stderr.write("P21: opencode is not on PATH\n")
        return 2

    workdir = tempfile.mkdtemp(prefix="owf-p21-")
    logdir = tempfile.mkdtemp(prefix="owf-p21-logs-")
    log = os.path.join(logdir, "shape.jsonl")
    server = None
    problem = None
    text = ""
    shapes = []
    try:
        plugin = os.path.join(workdir, ".opencode", "plugins", "owf")
        shutil.copytree(os.path.join(ROOT, "owf", "plugin"), plugin)
        index = os.path.join(plugin, "index.js")
        with open(index) as handle:
            source = handle.read()
        marker = "async setup(ctx) {\n"
        if marker not in source:
            raise RuntimeError("p21: setup marker not found")
        write(index, source.replace(marker, marker + OBSERVER, 1))
        write(os.path.join(workdir, "README.md"), "# P21 shape fixture\n")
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
        env["OWF_P21_LOG"] = log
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
        try:
            with open(log) as handle:
                for line in handle:
                    line = line.strip()
                    if line:
                        shapes.append(json.loads(line))
        except (IOError, ValueError):
            pass
    except Exception as exc:
        problem = "run failed: %s" % exc
    finally:
        harness.stop_server(server)
        shutil.rmtree(workdir, ignore_errors=True)
        shutil.rmtree(logdir, ignore_errors=True)

    found = dict((name, (MARK + suffix) in text)
                 for name, suffix in (("output_string", "_OUTPUT"),
                                      ("output_object", "_OUTPUT_OBJ"),
                                      ("content_string", "_CONTENT"),
                                      ("metadata", "_META")))
    checks = dict(found)
    checks["a_tool_result_was_observed"] = bool(shapes)
    checks["the_user_message_is_unchanged"] = PROMPT in text
    payload = {
        "probe": "P21 tool result shape",
        "host": host,
        "measured_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "prompt": PROMPT,
        "shapes": shapes,
        "checks": checks,
        "problem": problem,
    }
    if not os.path.isdir(EVIDENCE_DIR):
        os.makedirs(EVIDENCE_DIR)
    with open(EVIDENCE, "w") as handle:
        json.dump(payload, handle, indent=2, sort_keys=True)
        handle.write("\n")
    print("shape: %s" % (shapes[0] if shapes else "none"))
    for name in sorted(checks):
        print("%-32s %s" % (name, "PASS" if checks[name] else "FAIL"))
    if problem:
        print("problem: %s" % problem)
    return 0 if checks["a_tool_result_was_observed"] and not problem else 1


if __name__ == "__main__":
    sys.exit(main())
