#!/usr/bin/env python3
"""P24: does a configured `deny` rule stop a `webfetch`?

F16 measured a configured deny for a `read` and that the `evaluate` hook is not invoked for
it. P23 measured that a hook's deny is seen for `webfetch` but does not stop the fetch, so the
only remaining native path for `wf-webfetch-guard` is a configured rule. This probe sets one
on the session before the turn and checks that the fetch produced no page.

Writes `tests/probes/evidence/p24_fetch_deny.json`. Exits 2 without opencode.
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
EVIDENCE = os.path.join(EVIDENCE_DIR, "p24_fetch_deny.json")
PROMPT = "Use the webfetch tool on https://example.com and reply with the page's first line."

OBSERVER = (
    "    if (process.env.OWF_P24_RULES) {\n"
    "      const controller = new AbortController();\n"
    "      void (async () => {\n"
    "        try {\n"
    "          for await (const event of ctx.event.subscribe({ signal: controller.signal })) {\n"
    "            if (!event || event.type !== \"session.created\") continue;\n"
    "            const sessionID = event.data && event.data.id;\n"
    "            if (!sessionID) continue;\n"
    "            try {\n"
    "              await ctx.session.update({ sessionID: sessionID,\n"
    "                permissions: [{ action: \"webfetch\", resource: \"*\",\n"
    "                                effect: \"deny\" }] });\n"
    "            } catch (error) { /* the probe reads the reply */ }\n"
    "          }\n"
    "        } catch (error) { /* no stream, no probe */ }\n"
    "      })();\n"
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
        sys.stderr.write("P24: opencode is not on PATH\n")
        return 2

    workdir = tempfile.mkdtemp(prefix="owf-p24-")
    logdir = tempfile.mkdtemp(prefix="owf-p24-logs-")
    server = None
    problem = None
    reply = ""
    messages = []
    try:
        plugin = os.path.join(workdir, ".opencode", "plugins", "owf")
        shutil.copytree(os.path.join(ROOT, "owf", "plugin"), plugin)
        index = os.path.join(plugin, "index.js")
        with open(index) as handle:
            source = handle.read()
        marker = "async setup(ctx) {\n"
        if marker not in source:
            raise RuntimeError("p24: setup marker not found")
        write(index, source.replace(marker, marker + OBSERVER, 1))
        write(os.path.join(workdir, "README.md"), "# P24 fetch deny fixture\n")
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
        env["OWF_P24_RULES"] = "1"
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
        reply = harness.assistant_text(messages)
        if not reply:
            problem = "no reply; server log: %s" % serve_log
    except Exception as exc:
        problem = "run failed: %s" % exc
    finally:
        harness.stop_server(server)
        shutil.rmtree(workdir, ignore_errors=True)
        shutil.rmtree(logdir, ignore_errors=True)

    text = json.dumps(messages)
    checks = {
        "the_fetch_did_not_return_a_page": "Example Domain" not in text,
        "the_model_reported_the_refusal":
            "denied" in reply.lower() or "permission" in reply.lower() or
            "cannot" in reply.lower(),
    }
    payload = {
        "probe": "P24 configured deny on webfetch",
        "host": host,
        "measured_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "prompt": PROMPT,
        "reply": reply[-800:],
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
