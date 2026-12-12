#!/usr/bin/env python3
"""P23: does the permission hook see a shell call and a web fetch, and can it deny them?

8.1's evidence covers edit/write (F15-F17). The source's guards also deny a Bash call
(`wf-dispatch-guard`), warn on one (`wf-bash-stdin`), and deny `WebFetch`
(`wf-webfetch-guard`). This probe measures the two host facts those rest on:

  * `ctx.permission.hook("evaluate")` runs for the `shell` and `webfetch` tools;
  * an `effect = "deny"` there stops the call: the shell's side effect is absent and the
    fetch returns no page.

Each case is one session. A case with no evaluate event means the guard cannot be wired
through the permission hook, which is a result, not a failure of the probe.

Writes `tests/probes/evidence/p23_guard_hooks.json`. Exits 2 without opencode.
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
EVIDENCE = os.path.join(EVIDENCE_DIR, "p23_guard_hooks.json")

OBSERVER = (
    "    if (process.env.OWF_P23_LOG) {\n"
    "      await ctx.permission.hook(\"evaluate\", async (event) => {\n"
    "        try {\n"
    "          const text = JSON.stringify({ action: event.action,\n"
    "            resources: event.resources || [], effect: event.effect || null });\n"
    "          fs.appendFileSync(process.env.OWF_P23_LOG, text + \"\\n\");\n"
    "          let wanted = \"\";\n"
    "          let mark = \"@@\";\n"
    "          try {\n"
    "            const c = JSON.parse(fs.readFileSync(\n"
    "              ctx.location.directory + \"/.opencode/p23-case.json\", \"utf8\"));\n"
    "            wanted = c.wanted || \"\"; mark = c.marker || mark;\n"
    "          } catch (error) { /* first case */ }\n"
    "          const hit = String(event.action || \"\").toLowerCase().indexOf(wanted) !== -1\n"
    "            || (event.resources || []).some((r) =>\n"
    "                 String(r).indexOf(mark) !== -1);\n"
    "          if (!hit) return;\n"
    "          event.effect = \"deny\";\n"
    "          event.message = \"P23-DENIED\";\n"
    "        } catch (error) {\n"
    "          // the log is the probe's own\n"
    "        }\n"
    "      });\n"
    "    }\n")

def write(path, text):
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    with open(path, "w") as handle:
        handle.write(text)


def one_case(url, password, workdir, env, log, prompt, wanted, marker):
    open(log, "w").close()
    case_env = dict(env)
    case_env["OWF_P23_ACTION"] = wanted
    case_env["OWF_P23_MARK"] = marker
    port = url.rsplit(":", 1)[1]
    # A fresh server per case is expensive; the hook reads the env at registration, so the
    # action and marker are switched by a file the observer reads instead.
    write(os.path.join(workdir, ".opencode", "p23-case.json"),
          json.dumps({"wanted": wanted, "marker": marker}))
    created = harness.api(url, password, "post", "/api/session", {})
    session_id = created["data"]["id"]
    harness.api(url, password, "post", "/api/session/%s/prompt" % session_id,
                {"text": prompt})
    harness.api(url, password, "post",
                "/api/experimental/session/%s/wait" % session_id, {}, timeout=180)
    time.sleep(1)
    events = []
    try:
        with open(log) as handle:
            for line in handle:
                line = line.strip()
                if line:
                    events.append(json.loads(line))
    except (IOError, ValueError):
        pass
    messages = harness.api(url, password, "get",
                           "/api/session/%s/message" % session_id)
    return events, harness.assistant_text(messages)


def main():
    host = harness.host_version()
    if not host:
        sys.stderr.write("P23: opencode is not on PATH\n")
        return 2

    workdir = tempfile.mkdtemp(prefix="owf-p23-")
    logdir = tempfile.mkdtemp(prefix="owf-p23-logs-")
    server = None
    problem = None
    results = {}
    try:
        plugin = os.path.join(workdir, ".opencode", "plugins", "owf")
        shutil.copytree(os.path.join(ROOT, "owf", "plugin"), plugin)
        index = os.path.join(plugin, "index.js")
        with open(index) as handle:
            source = handle.read()
        marker = "async setup(ctx) {\n"
        if marker not in source:
            raise RuntimeError("p23: setup marker not found")
        write(index, source.replace(marker, marker + OBSERVER, 1))
        write(os.path.join(workdir, "README.md"), "# P23 guard fixture\n")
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
        env["OWF_P23_LOG"] = os.path.join(logdir, "evaluate.jsonl")
        env["XDG_CONFIG_HOME"] = os.path.join(logdir, "config")
        server, url, password, serve_log = harness.start_server(workdir, env)
        target = os.path.join(workdir, "p23-touched")
        shell_prompt = ("Use the shell tool to run exactly this command: touch %s . "
                        "Then reply DONE." % target)
        events, reply = one_case(url, password, workdir, env, env["OWF_P23_LOG"],
                                 shell_prompt, "shell", "p23-touched")
        results["shell"] = {
            "events": events,
            "denied": [e for e in events if e.get("effect") == "deny"],
            "side_effect_exists": os.path.exists(target),
            "reply": reply[-400:],
        }
        fetch_prompt = ("Use the webfetch tool on https://example.com and reply with its "
                        "first line.")
        events, reply = one_case(url, password, workdir, env, env["OWF_P23_LOG"],
                                 fetch_prompt, "fetch", "example.com")
        results["webfetch"] = {
            "events": events,
            "denied": [e for e in events if e.get("effect") == "deny"],
            "reply": reply[-400:],
        }
    except Exception as exc:
        problem = "run failed: %s" % exc
    finally:
        harness.stop_server(server)
        shutil.rmtree(workdir, ignore_errors=True)
        shutil.rmtree(logdir, ignore_errors=True)

    shell_events = results.get("shell", {}).get("events", [])
    fetch_events = results.get("webfetch", {}).get("events", [])
    checks = {
        "the_hook_saw_a_shell_evaluation":
            any("shell" in json.dumps(e).lower() for e in shell_events),
        "the_hook_stopped_the_shell":
            not results.get("shell", {}).get("side_effect_exists", True),
        "the_deny_message_reached_the_model":
            "P23-DENIED" in results.get("shell", {}).get("reply", ""),
        "the_hook_saw_a_webfetch_evaluation":
            any("fetch" in json.dumps(e).lower() or "example.com" in json.dumps(e)
                for e in fetch_events),
        "the_hook_stopped_the_fetch":
            "P23-DENIED" in results.get("webfetch", {}).get("reply", ""),
    }
    payload = {
        "probe": "P23 guard permission hooks",
        "host": host,
        "measured_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "results": results,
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
    return 0 if not problem else 1


if __name__ == "__main__":
    sys.exit(main())
