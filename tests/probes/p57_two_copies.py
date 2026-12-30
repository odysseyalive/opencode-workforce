#!/usr/bin/env python3
"""P57: with the workforce installed for the user and in the project, which copy's plugin starts?

Both copies carry the plugin id `owf.ledger`. Two running copies would write every record twice and
continue a turn twice, so the answer decides whether a project copy beside the user's is safe.

Each installed copy is given one line that logs its name when it is set up. A plugin with an id of
its own in the same project is the control: without it, a project whose plugins never load would
pass. No model is needed, so it costs nothing. Writes `tests/probes/evidence/p57_two_copies.json`.
Exits 2 when `opencode` is absent.
Python 3.6 floor (owf/platform.md): no f-strings, no capture_output=, no text=.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)

import p1_prompt as harness  # noqa: E402
import run_scripted as stub  # noqa: E402

EVIDENCE = os.path.join(HERE, "evidence", "p57_two_copies.json")
SAY = 'import owfP57 from "node:fs";\nconst owfSay = () => owfP57.appendFileSync(process.env.OWF_P57_LOG, "%s\\n");\n'
CONTROL = SAY % "control" + 'export default { id: "owf.p57control", async setup() { owfSay(); } };\n'


def mark(folder, name):
    """The installed copy under `folder` logs `name` when the host sets it up."""
    path = os.path.join(folder, "plugins", "owf", "index.js")
    with open(path, encoding="utf-8") as handle:
        text = handle.read()
    head = "async setup(ctx) {"
    if text.count(head) != 1:
        raise RuntimeError("no single setup in " + path)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(SAY % name + text.replace(head, head + " owfSay();"))


def main():
    if not harness.host_version():
        sys.stderr.write("P57: opencode is not on PATH\n")
        return 2
    base = tempfile.mkdtemp(prefix="owf-p57-")
    model = stub.Model(("127.0.0.1", 0), stub.Handler)
    thread = threading.Thread(target=model.serve_forever)
    thread.daemon = True
    thread.start()
    server, started, checks, problem = None, {}, {}, None
    try:
        tree, env = stub.prepare(base, model.server_port)
        user = os.path.join(env["HOME"], ".config", "opencode")
        mark(user, "user")
        for case in ("both", "project_only"):
            project, log = os.path.join(base, case), os.path.join(base, case + ".log")
            os.makedirs(project)
            subprocess.check_output(["bash", os.path.join(tree, "install"), "--project"],
                                    cwd=project, env=env, stdin=subprocess.DEVNULL, stderr=subprocess.STDOUT,
                                    timeout=60)
            mark(os.path.join(project, ".opencode"), "project")
            control = os.path.join(project, ".opencode", "plugins", "p57")
            os.makedirs(control)
            with open(os.path.join(control, "index.js"), "w") as handle:
                handle.write(CONTROL)
            with open(os.path.join(control, "package.json"), "w") as handle:
                handle.write('{"type": "module", "exports": "./index.js"}\n')
            if case == "project_only":
                shutil.rmtree(os.path.join(user, "plugins", "owf"))
            server, url, password, _ = harness.start_server(project, dict(env, OWF_P57_LOG=log))
            session = harness.api(url, password, "post", "/api/session", {})["data"]["id"]
            harness.api(url, password, "post", "/api/session/%s/prompt" % session, {"text": "hello"})
            harness.api(url, password, "post", "/api/experimental/session/%s/wait" % session, {})
            time.sleep(1)
            harness.stop_server(server)
            server = None
            with open(log) as handle:
                started[case] = sorted(handle.read().split())
        checks["with_both_installed_only_the_user_copy_starts"] = started["both"] == ["control", "user"]
        checks["without_the_user_copy_the_project_copy_starts"] = (
            started["project_only"] == ["control", "project"])
    except Exception as exc:
        problem = str(exc)
    finally:
        harness.stop_server(server)
        model.shutdown()
        model.server_close()
        subprocess.call(["pkill", "-f", os.path.join(base, "home")])
        shutil.rmtree(base, ignore_errors=True)
    passed = bool(checks) and all(checks.values()) and not problem
    with open(EVIDENCE, "w") as handle:
        json.dump({"probe": "P57", "host": harness.host_version(), "checks": checks,
                   "started": started, "pass": passed, "problem": problem,
                   "ran_at": time.strftime("%Y-%m-%dT%H:%M:%S%z")}, handle, indent=2, sort_keys=True)
        handle.write("\n")
    for name in sorted(checks):
        print("%-50s %s" % (name, "ok" if checks[name] else "FAIL"))
    if problem:
        print("problem: %s" % problem)
    print("P57: %s" % ("OK" if passed else "FAILED"))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
