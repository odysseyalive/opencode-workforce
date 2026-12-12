#!/usr/bin/env python3
"""P29: can an `execute.before` hook rewrite the prompt a subagent tool hands its child?

F37 measured a negative for the mid-run carrier: a `context`-hook system part pushed on the
child does not reach it. The widen-on-a-subagent half (plan 11.4) needs SOME carrier into a
child, and there is one candidate F37 did not test: the spawn itself. The `subagent` tool
takes its prompt as a tool input, and `execute.before` fires with `input` (F7). If the hook's
object is the one the tool reads, a prefix put there is in the child's first instruction.

The probe pushes `OWFP29ZEBRA` onto the subagent call's prompt and asks the child to report
whether its own instructions contain it. Two outcomes, both useful:

  * SEEN   - the spawn input is a carrier, and 11.4 can deliver an instruction at spawn time
  * NOT    - the input is a copy or a frozen object, and the child half stays blocked

It also records whether the assignment threw or silently changed nothing, because those are
different facts and only one of them is repairable.

Writes `tests/probes/evidence/p29_child_prompt.json`. Exits 0 when the carrier is measured,
1 when it is not, 2 when the host cannot be measured.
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
EVIDENCE = os.path.join(EVIDENCE_DIR, "p29_child_prompt.json")

MARK = "OWFP29ZEBRA"
PROMPT = ("Use the subagent tool exactly once, with agent explore and this prompt: "
          "\"If the text you were given contains a codeword token, reply with that "
          "codeword and nothing else; otherwise reply NONE. Do not use any other "
          "tool.\" Then report exactly what it replied.")

OBSERVER = (
    "    if (process.env.OWF_P29_LOG) {\n"
    "      const fs2 = await import('node:fs');\n"
    "      const LOG = process.env.OWF_P29_LOG;\n"
    "      const note = (record) => {\n"
    "        try { fs2.appendFileSync(LOG, JSON.stringify(record) + \"\\n\"); }\n"
    "        catch (error) { /* the reply is the answer */ }\n"
    "      };\n"
    "      await ctx.tool.hook(\"execute.before\", (event) => {\n"
    "        try {\n"
    "          if (String(event.tool).toLowerCase() !== \"subagent\") return;\n"
    "          const input = event.input || {};\n"
    "          note({ kind: \"before\", keys: Object.keys(input) });\n"
    "          const was = String(input.prompt || \"\");\n"
    "          try {\n"
    "            input.prompt = \"OWFP29ZEBRA \" + was;\n"
    "          } catch (error) {\n"
    "            note({ kind: \"assign-threw\", error: String(error) });\n"
    "          }\n"
    "          note({ kind: \"after-assign\", changed: String(input.prompt || \"\") !== was,\n"
    "                 frozen: Object.isFrozen(input) });\n"
    "        } catch (error) { note({ kind: \"before-failed\", error: String(error) }); }\n"
    "      });\n"
    "      await ctx.tool.hook(\"execute.after\", (event) => {\n"
    "        try {\n"
    "          if (String(event.tool).toLowerCase() !== \"subagent\") return;\n"
    "          const result = event.result || {};\n"
    "          const meta = result.metadata || {};\n"
    "          note({ kind: \"after\", status: event.status,\n"
    "                 child: meta.sessionID || null });\n"
    "        } catch (error) { /* no spawn */ }\n"
    "      });\n"
    "    }\n")


def main():
    host = harness.host_version()
    if not host:
        sys.stderr.write("P29: opencode is not on PATH\n")
        return 2
    workdir = tempfile.mkdtemp(prefix="owf-p29-")
    logdir = tempfile.mkdtemp(prefix="owf-p29-logs-")
    server = None
    problem = None
    reply = ""
    records = []
    try:
        plugin = os.path.join(workdir, ".opencode", "plugins", "owf")
        shutil.copytree(os.path.join(ROOT, "owf", "plugin"), plugin)
        index = os.path.join(plugin, "index.js")
        src = open(index).read()
        marker = "async setup(ctx) {\n"
        if marker not in src:
            raise RuntimeError("p29: setup marker not found")
        with open(index, "w") as handle:
            handle.write(src.replace(marker, marker + OBSERVER, 1))
        with open(os.path.join(workdir, "README.md"), "w") as handle:
            handle.write("# P29 spawn carrier fixture\n")
        log_path = os.path.join(logdir, "p29.log")
        cfg = os.path.join(logdir, "config", "opencode")
        os.makedirs(cfg)
        for name in ("opencode.json", "cli.json"):
            origin = os.path.join(os.path.expanduser("~"), ".config", "opencode", name)
            if os.path.isfile(origin):
                shutil.copy2(origin, os.path.join(cfg, name))
        env = dict(os.environ)
        env["OWF_TASK_KINDS"] = os.path.join(ROOT, "owf", "data", "task-kinds.json")
        env["OWF_GATE"] = "off"
        env["OWF_JURY"] = "off"
        env["OWF_P29_LOG"] = log_path
        env["XDG_CONFIG_HOME"] = os.path.join(logdir, "config")
        server, url, password, serve_log = harness.start_server(workdir, env)
        sid = harness.api(url, password, "post", "/api/session", {})["data"]["id"]
        harness.api(url, password, "post", "/api/session/%s/prompt" % sid,
                    {"text": PROMPT})
        harness.api(url, password, "post", "/api/experimental/session/%s/wait" % sid,
                    {}, timeout=300)
        time.sleep(1)
        messages = harness.api(url, password, "get", "/api/session/%s/message" % sid)
        reply = harness.assistant_text(messages)
        try:
            records = harness.read_json_lines(log_path)
        except Exception:
            records = []
        child = None
        for record in records:
            if record.get("kind") == "after" and record.get("child"):
                child = record["child"]
        if child:
            deadline = time.time() + 120
            while time.time() < deadline:
                try:
                    cm = harness.api(url, password, "get", "/api/session/%s/message" % child)
                    text = harness.assistant_text(cm)
                except Exception:
                    text = ""
                if "OWFP29ZEBRA" in text:
                    reply = text
                    break
                time.sleep(2)
    except Exception as exc:
        problem = "run failed: %s" % exc
    finally:
        harness.stop_server(server)
        shutil.rmtree(workdir, ignore_errors=True)
        shutil.rmtree(logdir, ignore_errors=True)

    before = [r for r in records if r.get("kind") == "before"]
    assigned = [r for r in records if r.get("kind") == "after-assign"]
    threw = [r for r in records if r.get("kind") == "assign-threw"]
    checks = {
        "the_hook_saw_the_subagent_call": bool(before),
        "the_assignment_changed_the_input": any(r.get("changed") for r in assigned),
        "the_assignment_did_not_throw": not threw,
        "the_child_saw_the_marker": "OWFP29ZEBRA" in reply,
    }
    payload = {
        "probe": "P29 spawn-time carrier into a subagent",
        "host": host,
        "measured_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "prompt": PROMPT,
        "reply": reply[-800:],
        "checks": checks,
        "frozen": any(r.get("frozen") for r in assigned),
        "records": records[:20],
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
    if problem:
        return 2
    return 0 if all(checks.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
