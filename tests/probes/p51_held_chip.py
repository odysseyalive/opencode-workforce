#!/usr/bin/env python3
"""P51: a job that holds the graphics chip is reported while it still runs, on a real server.

The defect (relayed by a peer session, 2026-12-24): a script whose loop never ended kept one
headless browser near 100%, the desktop kept locking up, and nobody was told, because the notice
waited for the job's own agent to make another call.

NO GRAPHICS LOAD IS MADE. The probe installs a copy of `wf-heavy` whose line is below zero, so any
reading counts as over it, and a stand-in `notify-send` that writes to a file. What is proven is
the path from a running job to the people who should hear, not the reading of a loaded chip.

Checks:
  held_job_tells_an_idle_session     a queued background job, its session idle
  light_job_is_watched               a background command the detector calls light
  child_job_tells_the_main_session   a subagent's job, naming the subagent to ask
  told_while_the_job_ran             each message came before its job ended
  desktop_told_without_the_command   the notification names the kind and folder only
  no_plugin_error                    nothing the plugin catches was written to the server log

Writes `evidence/p51_held_chip.json`. Exits 2 without opencode. Python 3.6 floor.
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
import p49_precall as stub_host  # noqa: E402

EVIDENCE = os.path.join(HERE, "evidence", "p51_held_chip.json")
IDLE_PLUGIN = 'export default { id: "owf.p51idle", async setup() {} };\n'
SECRET = "s3cret-token"
SECONDS = 16


def main():
    host = harness.host_version()
    if not host:
        print("SKIP: opencode is not on PATH")
        return 2
    base = tempfile.mkdtemp(prefix="owf-p51-")
    config = os.path.join(base, "project", ".opencode")
    os.makedirs(os.path.join(config, "bin"))
    shutil.copytree(os.path.join(ROOT, "owf", "plugin"), os.path.join(config, "plugins", "owf"))
    shutil.copytree(os.path.join(ROOT, "owf", "data"), os.path.join(config, "plugins", "data"))
    with open(os.path.join(ROOT, "owf", "bin", "wf-heavy")) as handle:
        source = handle.read()
    line = 'GPU_PERCENT = _env_float("WF_HEAVY_GPU_PERCENT", 80)'
    with open(os.path.join(config, "bin", "wf-heavy"), "w") as handle:
        handle.write(source.replace(line, "GPU_PERCENT = -1"))
    stubs, told = os.path.join(base, "stubs"), os.path.join(base, "desktop")
    os.makedirs(stubs)
    with open(os.path.join(stubs, "notify-send"), "w") as handle:
        handle.write('#!/bin/sh\necho "$@" >> %s\n' % told)
    os.chmod(os.path.join(stubs, "notify-send"), 0o755)
    server = stub = None
    checks, measured, problem = {}, {}, None
    try:
        server, url, password, root, stub = stub_host.boot(base, IDLE_PLUGIN, {
            "OWF_JURY": "off", "OWF_GATE": "off", "OWF_BIN": "/nonexistent",
            "OWF_WORKLIST": "off", "PATH": stubs + os.pathsep + os.environ["PATH"],
            "WORKFORCE_HEAVY_JOBS": "4", "WF_HEAVY_DIR": os.path.join(base, "lane"),
            "WF_HEAVY_SAMPLE_SECONDS": "1", "WF_HEAVY_WATCH_SECONDS": "1",
            "WF_HEAVY_GPU_SECONDS": "1", "WF_HEAVY_GPU_ESCALATE_SECONDS": "3"})
        for name in ("held", "light", "kid"):
            with open(os.path.join(root, "%s.py" % name), "w") as handle:
                handle.write("import time\ntime.sleep(%d)\nopen(%r, 'w').write(str(time.time()))\n"
                             % (SECONDS, os.path.join(base, name + ".ended")))

        def start(calls):
            made = harness.api(url, password, "post", "/api/session",
                               {"location": {"directory": root}})
            session = (made.get("data") or made)["id"]
            harness.api(url, password, "post", "/api/session/%s/prompt" % session,
                        {"text": "CALLS " + json.dumps(calls)})
            return session

        def shell(command):
            return ["shell", {"command": command, "background": True}]

        def heard(session):
            data = harness.api(url, password, "get", "/api/session/%s/message" % session)
            return [m.get("text") or "" for m in data["data"]
                    if "Graphics load held" in (m.get("text") or "")]

        jobs = {
            "held": start([shell("TOKEN=" + SECRET + " python3 -m unittest held")]),
            "light": start([shell("python3 light.py --token=" + SECRET)]),
            "kid": start([["subagent", {"agent": "general", "description": "run it",
                                        "prompt": "CALLS " + json.dumps(
                                            [shell("python3 -m unittest kid")])}]]),
        }
        texts, at = {}, {}
        deadline = time.time() + SECONDS + 6
        while time.time() < deadline and len(texts) < len(jobs):
            for name, session in jobs.items():
                if name not in texts and heard(session):
                    texts[name], at[name] = heard(session)[0], time.time()
            time.sleep(0.5)
        while time.time() < deadline and not all(
                os.path.exists(os.path.join(base, name + ".ended")) for name in jobs):
            time.sleep(0.5)
        ended = {}
        for name in jobs:
            with open(os.path.join(base, name + ".ended")) as handle:
                ended[name] = float(handle.read())
        measured["seconds_before_the_job_ended"] = dict(
            (name, round(ended[name] - at[name], 1)) for name in at)
        measured["texts"] = dict((name, text[:700]) for name, text in texts.items())
        measured["times_told"] = dict((name, len(heard(s))) for name, s in jobs.items())
        checks["held_job_tells_an_idle_session"] = "held" in texts
        checks["light_job_is_watched"] = "light" in texts
        checks["child_job_tells_the_main_session"] = "sessionID ses_" in texts.get("kid", "")
        checks["told_while_the_job_ran"] = (len(at) == 3
                                            and all(at[name] < ended[name] for name in at))
        with open(told) as handle:
            measured["desktop"] = handle.read()[:900]
        checks["desktop_told_without_the_command"] = (
            "holding the graphics chip" in measured["desktop"]
            and SECRET not in measured["desktop"])
        with open(os.path.join(root, "serve.log")) as handle:
            errors = [row.strip()[:300] for row in handle if row.startswith("owf.")]
        measured["errors"] = errors[:5]
        checks["no_plugin_error"] = not errors
    except Exception as exc:
        problem = "run failed: %r" % exc
    finally:
        harness.stop_server(server)
        if stub:
            stub.shutdown()
            stub.server_close()
        shutil.rmtree(base, ignore_errors=True)
    with open(EVIDENCE, "w") as handle:
        handle.write(json.dumps({"probe": "P51", "host": host, "checks": checks,
                                 "measured": measured, "problem": problem,
                                 "ran_at": time.strftime("%Y-%m-%dT%H:%M:%S%z")},
                                indent=1, sort_keys=True) + "\n")
    for name in sorted(checks):
        print("  %-42s %s" % (name, "PASS" if checks[name] else "FAIL"))
    if problem:
        print("problem: " + problem)
    return 0 if len(checks) == 6 and all(checks.values()) and not problem else 1


if __name__ == "__main__":
    sys.exit(main())
