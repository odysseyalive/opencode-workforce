#!/usr/bin/env python3
"""P16: what a `task` spawn exposes, so the work list can link and track it.

The upstream says each spawn is linked to an issue and "the Work list tracks it until it hands
back" (`wf-task-tag`, DISPATCH_LINE). The port cannot copy that sentence without knowing what
OpenCode gives it. This probe runs one turn that asks for exactly one spawn, with the real
plugin copied and one logging hook injected at the top of its `setup` (the host loads one plugin
directory; a second one beside it did not load, and P16's first run recorded that). It captures:

  * every tool id the host reports, and the spawn call's status,
  * the spawn input's keys, agent and prompt length (never the prompt's words),
  * the spawn result's key names and any session id it carries,
  * the child session and its parentID,
  * what the real ledger recorded for the call.

Writes `tests/probes/evidence/p16_spawn.json`. Exits 2 when `opencode` is not on PATH.

Python 3.6 floor (owf/platform.md § Header): no f-strings, no capture_output=, no text=.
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
EVIDENCE = os.path.join(EVIDENCE_DIR, "p16_spawn.json")

PROMPT = ("Use the subagent tool exactly once to spawn a subagent with this prompt: "
          "'Read README.md and reply with its first line.' "
          "Then reply with exactly SPAWN-DONE, and use no other tool.")

# Injected at the top of setup(ctx), probe only. Schema, not words: key names, the subagent id,
# the prompt's length, and any value that looks like a session id.
SPY = r"""
    if (process.env.OWF_SPY_OUT) {
      const spyWrite = (record) => {
        try {
          fs.appendFileSync(process.env.OWF_SPY_OUT, JSON.stringify(record) + "\n");
        } catch (error) {
          // The probe reads the absence.
        }
      };
      await ctx.tool.hook("execute.before", (event) => {
        const input = event.input || {};
        spyWrite({
          kind: "before",
          at: new Date().toISOString(),
          tool: event.tool || null,
          inputKeys: Object.keys(input),
          agent: input.agent || input.subagent_type || null,
        });
      });
      await ctx.tool.hook("execute.after", (event) => {
        const input = event.input || {};
        const result = event.result || {};
        const metadata = result.metadata || {};
        const output = result.output || {};
        const ids = {};
        for (const block of [metadata, output, result]) {
          for (const key of Object.keys(block || {})) {
            const value = String(block[key] || "");
            if (/^(ses_|msg_|prt_)/.test(value)) ids[key] = value;
          }
        }
        spyWrite({
          kind: "after",
          at: new Date().toISOString(),
          tool: event.tool || null,
          status: event.status || null,
          agent: input.agent || input.subagent_type || null,
          description: typeof input.description === "string" ? input.description : null,
          promptChars: typeof input.prompt === "string" ? input.prompt.length : null,
          resultKeys: Object.keys(result),
          metadataKeys: Object.keys(metadata),
          outputKeys: Object.keys(output),
          ids: ids,
          contentTypes: Array.isArray(result.content)
            ? result.content.map((part) => part && part.type) : null,
          error: event.error
            ? String(event.error.message || event.error).slice(0, 200) : null,
        });
      });
    }
"""


def write(path, text):
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    with open(path, "w") as handle:
        handle.write(text)


def read_lines(path):
    records = []
    try:
        with open(path) as handle:
            for line in handle:
                line = line.strip()
                if not line:
                    continue
                try:
                    records.append(json.loads(line))
                except ValueError:
                    pass
    except IOError:
        pass
    return records


def main():
    host = harness.host_version()
    if not host:
        sys.stderr.write("P16: opencode is not on PATH\n")
        return 2

    workdir = tempfile.mkdtemp(prefix="owf-p16-")
    logdir = tempfile.mkdtemp(prefix="owf-p16-logs-")
    server = None
    records = []
    children = []
    session_id = None
    problem = None
    ledger = []
    issue_rows = []
    try:
        plugin = os.path.join(workdir, ".opencode", "plugins", "owf")
        shutil.copytree(os.path.join(ROOT, "owf", "plugin"), plugin)
        index = os.path.join(plugin, "index.js")
        with open(index) as handle:
            source = handle.read()
        marker = "async setup(ctx) {\n"
        if marker not in source:
            raise RuntimeError("p16: index.js setup marker not found")
        source = source.replace(marker, marker + SPY, 1)
        write(index, source)
        write(os.path.join(workdir, "README.md"), "# P16 spawn fixture\nfirst line here\n")
        config = os.path.join(logdir, "config", "opencode")
        os.makedirs(config)
        for name in ("opencode.json", "cli.json"):
            origin = os.path.join(os.path.expanduser("~"), ".config", "opencode", name)
            if os.path.isfile(origin):
                shutil.copy2(origin, os.path.join(config, name))
        env = dict(os.environ)
        env["OWF_TASK_KINDS"] = os.path.join(ROOT, "owf", "data", "task-kinds.json")
        env["OWF_JURY"] = "off"
        env["OWF_GATE"] = "off"
        env["OWF_SPY_OUT"] = os.path.join(logdir, "spy.jsonl")
        env["XDG_CONFIG_HOME"] = os.path.join(logdir, "config")
        server, url, password, serve_log = harness.start_server(workdir, env)
        created = harness.api(url, password, "post", "/api/session", {})
        session_id = created["data"]["id"]
        harness.api(url, password, "post", "/api/session/%s/prompt" % session_id,
                    {"text": PROMPT})
        harness.api(url, password, "post",
                    "/api/experimental/session/%s/wait" % session_id, {},
                    timeout=240)
        time.sleep(1)
        records = read_lines(env["OWF_SPY_OUT"])
        listing = harness.api(url, password, "get", "/api/session")
        rows = (listing or {}).get("data") or []
        if isinstance(rows, dict):
            rows = rows.get("sessions") or []
        for row in rows:
            if row.get("parentID") == session_id:
                children.append({"id": row.get("id"), "parentID": row.get("parentID"),
                                 "agent": row.get("agent")})
        for current, _dirs, files in os.walk(os.path.join(workdir, ".opencode",
                                                          "workforce", "ledger")):
            for name in files:
                ledger.extend(read_lines(os.path.join(current, name)))
        for current, _dirs, files in os.walk(os.path.join(workdir, ".opencode",
                                                          "workforce", "issues")):
            for name in files:
                try:
                    with open(os.path.join(current, name)) as handle:
                        record = json.load(handle)
                except (IOError, ValueError):
                    continue
                if not isinstance(record, dict):
                    continue
                for issue in record.get("issues") or []:
                    for row in issue.get("items") or []:
                        if row.get("channel") == "spawn":
                            issue_rows.append(row)
    except Exception as exc:
        problem = "run failed: %s" % exc
    finally:
        harness.stop_server(server)
        shutil.rmtree(workdir, ignore_errors=True)
        shutil.rmtree(logdir, ignore_errors=True)

    befores = [r for r in records if r.get("kind") == "before"]
    afters = [r for r in records if r.get("kind") == "after"]
    spawn_after = [r for r in afters
                   if r.get("tool") in ("subagent", "task", "agent")]
    spawn_before = [r for r in befores
                    if r.get("tool") in ("subagent", "task", "agent")]
    tools = []
    for record in afters:
        if record.get("tool") not in tools:
            tools.append(record.get("tool"))
    checks = {
        "the_spawn_tool_fired_execute_after": bool(spawn_after),
        "the_host_calls_it_subagent": any(r.get("tool") == "subagent" for r in afters),
        "the_input_names_the_subagent": bool(spawn_before and spawn_before[0].get("agent")),
        "the_result_exposes_a_child_session_id":
            bool(spawn_after and spawn_after[0].get("ids")),
        "a_child_session_carries_the_parent": bool(children),
        "the_ledger_recorded_the_spawn": any(
            row.get("tool") in ("subagent", "task") for row in ledger
            if row.get("record") == "tool"),
        "the_spawn_handed_back_in_this_turn":
            bool(spawn_after and spawn_after[0].get("status") == "completed"),
        "the_issue_record_carries_the_spawn_row": bool(
            issue_rows and issue_rows[0].get("state") == "done" and
            issue_rows[0].get("child")),
    }
    payload = {
        "probe": "P16 spawn shape",
        "host": host,
        "measured_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "prompt": PROMPT,
        "main_session": session_id,
        "tools_seen": tools,
        "spawn_before": spawn_before,
        "spawn_after": spawn_after,
        "child_sessions": children,
        "ledger_tools": [
            {"tool": row.get("tool"), "status": row.get("status"),
             "senses": row.get("senses")}
            for row in ledger if row.get("record") == "tool"],
        "issue_spawn_rows": issue_rows,
        "checks": checks,
        "problem": problem,
    }
    if not os.path.isdir(EVIDENCE_DIR):
        os.makedirs(EVIDENCE_DIR)
    write(EVIDENCE, json.dumps(payload, indent=2, sort_keys=True) + "\n")
    print(json.dumps(checks, indent=2, sort_keys=True))
    print("tools     %s" % ", ".join(str(t) for t in tools))
    print("evidence  %s" % EVIDENCE)
    if problem:
        print("problem   %s" % problem)
        return 1
    return 0 if all(checks.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
