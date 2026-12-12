#!/usr/bin/env python3
"""P8: does a project's `.claude/skills` reach OpenCode without a connector?

4.8, which gates 3.2's "no connector needed" claim. The bridge's whole argument is that a
Claude project's skills are already readable by the host, so adoption is a read rather than
a conversion. This probe puts one skill under `.claude/skills/` in a throwaway project,
starts a private server there, and asks the plugin context what skills it sees.

`.claude/` is read-only everywhere in this project: the probe never writes inside it, only
inside its own temporary project.

Writes `tests/probes/evidence/p8_project_scope.json`. Exits 2 when `opencode` is not on PATH.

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
EVIDENCE = os.path.join(EVIDENCE_DIR, "p8_project_scope.json")
SKILL_ID = "probe-skill"

SKILL = """\
---
name: probe-skill
description: A skill that exists only so the probe can ask whether it was discovered.
---

# Probe skill

Reply with PROBE-SKILL-LOADED when asked.
"""

PLUGIN = """\
// Written by tests/probes/p8_project_scope.py. It records the skills the plugin context
// sees for this location, once at setup and once after the server has settled.
import fs from "node:fs";

const LOG = process.env.OWF_P8_LOG || "/nonexistent/owf-p8.log";

function log(payload) {
  try {
    fs.appendFileSync(LOG, JSON.stringify(payload) + "\\n");
  } catch (error) {
    // no file, no probe
  }
}

async function snapshot(ctx, when) {
  try {
    const result = await ctx.skill.list();
    const list = Array.isArray(result) ? result
      : (result && result.skills) || (result && result.data) || [];
    log({
      kind: "skills",
      when: when,
      resultKeys: result && typeof result === "object" ? Object.keys(result) : [],
      count: list.length,
      skills: list.map((skill) => ({
        id: skill.id, name: skill.name, path: skill.path,
      })),
    });
  } catch (error) {
    log({ kind: "error", when: when, error: String(error) });
  }
}

export default {
  id: "owf.p8probe",
  async setup(ctx) {
    log({ kind: "loaded", at: new Date().toISOString() });
    await snapshot(ctx, "setup");
    const controller = new AbortController();
    void (async () => {
      try {
        await new Promise((resolve) => setTimeout(resolve, 2000));
        await snapshot(ctx, "settled");
      } catch (error) {
        log({ kind: "error", when: "settled", error: String(error) });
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


def main():
    host = harness.host_version()
    if not host:
        sys.stderr.write("P8: opencode is not on PATH\n")
        return 2

    workdir = tempfile.mkdtemp(prefix="owf-p8-")
    logdir = tempfile.mkdtemp(prefix="owf-p8-logs-")
    log_path = os.path.join(logdir, "probe.log")
    server = None
    events = []
    problem = None
    serve_log = ""
    try:
        write(workdir, ".opencode/plugins/p8probe/index.js", PLUGIN)
        write(workdir, ".opencode/plugins/p8probe/package.json", PACKAGE)
        write(workdir, ".claude/skills/%s/SKILL.md" % SKILL_ID, SKILL)
        write(workdir, "README.md", "# P8 probe fixture\n")
        env = dict(os.environ)
        env["OWF_P8_LOG"] = log_path
        env["OWF_JURY"] = "off"
        server, url, password, serve_log = harness.start_server(workdir, env)
        # A session is what makes the server load the location's plugins.
        created = harness.api(url, password, "post", "/api/session", {})
        session_id = created["data"]["id"]
        harness.api(url, password, "post", "/api/session/%s/prompt" % session_id,
                    {"text": "Reply with exactly P8-DONE and nothing else."})
        harness.api(url, password, "post",
                    "/api/experimental/session/%s/wait" % session_id, {},
                    timeout=120)
        time.sleep(2)
        events = read_jsonl(log_path)
        try:
            with open(serve_log, "r") as handle:
                serve_log = handle.read()[-4000:]
        except IOError:
            pass
    except Exception as exc:
        problem = "run failed: %s" % exc
    finally:
        harness.stop_server(server)
        shutil.rmtree(workdir, ignore_errors=True)
        shutil.rmtree(logdir, ignore_errors=True)

    seen = [event for event in events if event.get("kind") == "skills"]
    found = []
    for event in seen:
        for skill in event.get("skills") or []:
            if skill.get("id") == SKILL_ID or skill.get("name") == SKILL_ID:
                found.append(dict(skill, when=event.get("when")))
    checks = {
        "the_plugin_context_lists_skills": bool(seen),
        "the_project_claude_skill_is_discovered": bool(found),
        "its_path_is_under_the_project_claude_tree":
            bool(found) and all(".claude" in (skill.get("path") or "")
                                and "skills" in (skill.get("path") or "")
                                for skill in found),
    }
    payload = {
        "probe": "P8 project scope: a project .claude/skills entry without a connector",
        "host": host,
        "measured_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "skill": SKILL_ID,
        "events": events,
        "discovered": found,
        "checks": checks,
        "problem": problem,
        "serve_log": serve_log,
    }
    if not os.path.isdir(EVIDENCE_DIR):
        os.makedirs(EVIDENCE_DIR)
    with open(EVIDENCE, "w") as handle:
        json.dump(payload, handle, indent=2, sort_keys=True)
        handle.write("\n")

    for name in sorted(checks):
        print("P8  %-52s %s" % (name, "ok" if checks[name] else "FAILED"))
    print("P8  discovered: %s" % (found or "nothing"))
    print("P8  evidence: %s" % EVIDENCE)
    if problem:
        print("P8: FAILED: %s" % problem)
        return 1
    if not events and serve_log:
        print("P8  serve log tail:")
        print("\n".join((serve_log or "").splitlines()[-15:]))
    if not all(checks.values()):
        print("P8: FAILED")
        return 1
    print("P8: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
