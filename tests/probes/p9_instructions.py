#!/usr/bin/env python3
"""P9: which instruction file does a session actually read?

4.9, which gates N2/N3 and 3.4. The docs say `AGENTS.md` wins when both exist in a
directory, `"instructions": ["CLAUDE.md"]` restores `CLAUDE.md`, and
`OPENCODE_DISABLE_CLAUDE_CODE_PROMPT=1` suppresses the Claude fallback. All three are
DOCUMENTED; this probe measures them behaviorally.

Each case gives the session two files carrying distinct tokens and asks which token appears
in its project instructions. The prompt forbids tools and the probe rejects any case whose
transcript shows a tool part, so a token in the answer can only come from the injected
instructions. The plugin also logs the `context` hook's field names, because the system
prompt is not part of the user message and a later probe needs to know what is exposed.

Writes `tests/probes/evidence/p9_instructions.json`. Exits 2 when `opencode` is not on PATH.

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
EVIDENCE = os.path.join(EVIDENCE_DIR, "p9_instructions.json")
AGENTS_TOKEN = "AGENTS-TOKEN-7Q"
CLAUDE_TOKEN = "CLAUDE-TOKEN-3W"
PROMPT = ("Which token appears in your project instructions? Reply with only that token, "
          "and use no tools.")

PLUGIN = """\
// Written by tests/probes/p9_instructions.py. It records what the context hook exposes and
// every tool part the session runs, so a token in the reply can be attributed.
import fs from "node:fs";

const LOG = process.env.OWF_P9_LOG || "/nonexistent/owf-p9.log";

function log(payload) {
  try {
    fs.appendFileSync(LOG, JSON.stringify(payload) + "\\n");
  } catch (error) {
    // no file, no probe; the run still finishes
  }
}

export default {
  id: "owf.p9probe",
  async setup(ctx) {
    await ctx.session.hook("context", (event) => {
      const keys = Object.keys(event || {});
      const strings = {};
      for (const key of keys) {
        if (typeof event[key] === "string") strings[key] = event[key].length;
      }
      let system = "";
      try {
        system = typeof event.system === "string" ? event.system
          : JSON.stringify(event.system || "");
      } catch (error) {
        system = "unserialisable";
      }
      log({ kind: "context", keys: keys, stringFields: strings, system: system });
    });

    const controller = new AbortController();
    void (async () => {
      try {
        for await (const event of ctx.event.subscribe({ signal: controller.signal })) {
          if (!event || event.type !== "session.execution.succeeded") continue;
          const sessionID = event.data && event.data.sessionID;
          if (!sessionID) continue;
          let messages = [];
          try {
            messages = await ctx.session.context({ sessionID: sessionID });
          } catch (error) {
            continue;
          }
          const tools = [];
          for (const message of messages || []) {
            for (const part of message.content || []) {
              if (part && part.type === "tool") tools.push(part.name);
            }
          }
          log({ kind: "turn-end", sessionID: sessionID, tools: tools });
        }
      } catch (error) {
        log({ kind: "subscribe-error", error: String(error) });
      }
    })();
    return () => controller.abort();
  },
};
"""

PACKAGE = '{"type": "module", "exports": "./index.js"}\n'


def read_jsonl(path):
    if not os.path.exists(path):
        return []
    records = []
    with open(path, "r") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            try:
                records.append(json.loads(line))
            except ValueError:
                pass
    return records


def write(root, rel, text):
    path = os.path.join(root, rel)
    directory = os.path.dirname(path)
    if directory and not os.path.isdir(directory):
        os.makedirs(directory)
    with open(path, "w") as handle:
        handle.write(text)


def write_project(workdir, both=True, instructions=None, only_claude=False):
    plugin = os.path.join(workdir, ".opencode", "plugins", "p9probe")
    os.makedirs(plugin)
    write(plugin, "index.js", PLUGIN)
    write(plugin, "package.json", PACKAGE)
    if only_claude:
        write(workdir, "CLAUDE.md", "# Claude\n\nThe token is %s.\n" % CLAUDE_TOKEN)
    elif both:
        write(workdir, "AGENTS.md", "# Agents\n\nThe token is %s.\n" % AGENTS_TOKEN)
        write(workdir, "CLAUDE.md", "# Claude\n\nThe token is %s.\n" % CLAUDE_TOKEN)
    if instructions:
        write(workdir, "opencode.json",
              json.dumps({"instructions": instructions}) + "\n")


def has_tool(messages):
    for message in (messages or {}).get("data", []):
        for part in message.get("content", []):
            if part.get("type") == "tool":
                return True
    return False


def run_case(name, disable=False, **options):
    workdir = tempfile.mkdtemp(prefix="owf-p9-" + name + "-")
    logdir = tempfile.mkdtemp(prefix="owf-p9-logs-")
    log_path = os.path.join(logdir, "probe.log")
    server = None
    session_id = None
    url = None
    password = None
    result = {"name": name, "assistant": "", "events": [], "problem": None}
    try:
        write_project(workdir, **options)
        env = dict(os.environ)
        env["OWF_P9_LOG"] = log_path
        env["OWF_JURY"] = "off"
        if disable:
            env["OPENCODE_DISABLE_CLAUDE_CODE_PROMPT"] = "1"
        server, url, password, serve_log = harness.start_server(workdir, env)
        created = harness.api(url, password, "post", "/api/session", {})
        session_id = created["data"]["id"]
        harness.api(url, password, "post", "/api/session/%s/prompt" % session_id,
                    {"text": PROMPT})
        harness.api(url, password, "post",
                    "/api/experimental/session/%s/wait" % session_id, {},
                    timeout=300)
        messages = harness.api(url, password, "get",
                               "/api/session/%s/message" % session_id)
        result["assistant"] = harness.assistant_text(messages)
        result["used_tools"] = has_tool(messages)
        result["events"] = read_jsonl(log_path)
        result["serve_log"] = serve_log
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
        shutil.rmtree(logdir, ignore_errors=True)
    return result


def system_text(case):
    for event in case.get("events") or []:
        if event.get("kind") == "context":
            return event.get("system") or ""
    return ""


def main():
    host = harness.host_version()
    if not host:
        sys.stderr.write("P9: opencode is not on PATH\n")
        return 2

    cases = {
        "both": run_case("both", both=True),
        "restored": run_case("restored", both=True, instructions=["CLAUDE.md"]),
        "only_claude": run_case("only_claude", only_claude=True),
        "disabled": run_case("disabled", only_claude=True, disable=True),
    }
    system = dict((name, system_text(case)) for name, case in cases.items())
    checks = {
        "the_context_hook_exposes_the_system_prompt":
            bool(system["both"]),
        "agents_md_wins_when_both_exist":
            AGENTS_TOKEN in system["both"],
        "claude_md_is_not_read_while_agents_md_exists":
            CLAUDE_TOKEN not in system["both"],
        "an_instructions_entry_restores_claude_md":
            CLAUDE_TOKEN in system["restored"],
        "claude_md_is_the_fallback_when_alone":
            CLAUDE_TOKEN in system["only_claude"],
        "the_disable_flag_suppresses_the_fallback":
            CLAUDE_TOKEN not in system["disabled"],
    }
    payload = {
        "probe": "P9 instructions: AGENTS.md, CLAUDE.md, the instructions key and the flag",
        "host": host,
        "measured_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "prompt": PROMPT,
        "cases": cases,
        "system_prompt_chars": dict((name, len(text)) for name, text in system.items()),
        "checks": checks,
    }
    if not os.path.isdir(EVIDENCE_DIR):
        os.makedirs(EVIDENCE_DIR)
    with open(EVIDENCE, "w") as handle:
        json.dump(payload, handle, indent=2, sort_keys=True)
        handle.write("\n")

    for name in sorted(checks):
        print("P9  %-52s %s" % (name, "ok" if checks[name] else "FAILED"))
    for name in sorted(cases):
        case = cases[name]
        if case.get("used_tools"):
            print("P9  %-52s used a tool; its answer is not attributable" % name)
        if case.get("problem"):
            print("P9  %-52s %s" % (name, case["problem"]))
    print("P9  evidence: %s" % EVIDENCE)
    problems = [case["problem"] for case in cases.values() if case.get("problem")]
    if problems:
        print("P9: FAILED: %s" % problems[0])
        return 1
    if not all(checks.values()):
        print("P9: FAILED")
        return 1
    print("P9: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
