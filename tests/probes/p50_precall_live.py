#!/usr/bin/env python3
"""P50: the shipped plugin's refusals, queue and step notices, on a real `opencode serve`.

The defect this prevents is a mechanism that passes its unit tests and never runs: the turn
budget sat in the payload for ten days, tested and imported by nothing. The unit tests use a fake
host; this uses the installed one, with a stub model that makes the calls named in each prompt.

Checks, and the facts they record (owf/platform.md F48 to F50):
  long_wait_refused        a main session's foreground `timeout` over two minutes does not run
  heavy_jobs_take_turns    two sessions' heavy commands never overlap
  light_call_not_held      a light command runs while the queue is full
  capped_child_warned      an agent with `steps: 6` is told before its tools stop
  cut_child_marked         its row on the parent's issue reads `handoff`
  resume_gets_allowance    sent more work, the same child runs again and is warned again
  child_order_is_gated     a child that answers an evidence ask with no evidence is continued once
  no_plugin_error          nothing the plugin catches was written to the server log

The lane is a temporary directory, so the computer's real queue is not touched. Writes
`evidence/p50_precall_live.json`. Exits 2 without opencode. Python 3.6 floor.
"""

import glob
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

EVIDENCE = os.path.join(HERE, "evidence", "p50_precall_live.json")
IDLE_PLUGIN = 'export default { id: "owf.p50idle", async setup() {} };\n'
GATED = "How many files are in this project? Count them and check every one of them exists."


def main():
    host = harness.host_version()
    if not host:
        print("SKIP: opencode is not on PATH")
        return 2
    base = tempfile.mkdtemp(prefix="owf-p50-")
    root = os.path.join(base, "project")
    config = os.path.join(root, ".opencode")
    os.makedirs(os.path.join(config, "agents"))
    os.makedirs(os.path.join(config, "bin"))
    shutil.copytree(os.path.join(ROOT, "owf", "plugin"), os.path.join(config, "plugins", "owf"))
    shutil.copytree(os.path.join(ROOT, "owf", "data"), os.path.join(config, "plugins", "data"))
    shutil.copy2(os.path.join(ROOT, "owf", "bin", "wf-heavy"), os.path.join(config, "bin"))
    with open(os.path.join(config, "agents", "capped.md"), "w") as handle:
        handle.write("---\ndescription: a capped helper\nmode: subagent\nsteps: 6\n---\nWork.\n")
    server = stub = None
    checks, measured, problem = {}, {}, None
    try:
        server, url, password, root, stub = stub_host.boot(base, IDLE_PLUGIN, {
            "OWF_JURY": "off", "OWF_BIN": "/nonexistent", "OWF_WORKLIST": "off",
            "WF_HEAVY_DIR": os.path.join(base, "lane"), "WF_HEAVY_MAIN_HOLD": "30"})

        def start(calls):
            made = harness.api(url, password, "post", "/api/session",
                               {"location": {"directory": root}})
            session = (made.get("data") or made)["id"]
            send(session, calls)
            return session

        def send(session, calls):
            harness.api(url, password, "post", "/api/session/%s/prompt" % session,
                        {"text": "CALLS " + json.dumps(calls)})

        def finish(session):
            harness.api(url, password, "post", "/api/experimental/session/%s/wait" % session,
                        {}, timeout=90)

        def states(session):
            data = harness.api(url, password, "get", "/api/session/%s/message" % session)
            return [part.get("state") or {} for m in data["data"] if m.get("type") == "assistant"
                    for part in m.get("content") or [] if part.get("type") == "tool"]

        def agents(session):
            path = os.path.join(config, "workforce", "issues", session + ".json")
            if not os.path.exists(path):
                return []
            with open(path) as handle:
                return [a for issue in json.load(handle)["issues"]
                        for a in issue.get("agents") or []]

        ran = os.path.join(base, "ran")
        session = start([["shell", {"command": "touch " + ran, "timeout": 300000}]])
        finish(session)
        state = states(session)[0]
        measured["long_wait"] = json.dumps(state)[:400]
        checks["long_wait_refused"] = (not os.path.exists(ran) and state["status"] == "error"
                                       and "background: true" in json.dumps(state))

        log = os.path.join(base, "jobs")
        # One simple command, which its shell replaces itself with: the ordinary `npm test`.
        for name in ("a", "b"):
            with open(os.path.join(root, "job_%s.py" % name), "w") as handle:
                handle.write("import time\nfor word in ('start', 'end'):\n"
                             "    open(%r, 'a').write(word + ' %s\\n')\n    time.sleep(4)\n"
                             % (log, name))
        pair = [start([["shell", {"command": "python3 -m unittest job_" + name}]])
                for name in ("a", "b")]
        time.sleep(2)
        began = time.time()
        light = start([["shell", {"command": "echo light"}]])
        finish(light)
        measured["light_seconds"] = round(time.time() - began, 2)
        for session in pair:
            finish(session)
        with open(log) as handle:
            measured["jobs"] = [line.strip() for line in handle]
        order = measured["jobs"]
        checks["heavy_jobs_take_turns"] = (len(order) == 4 and order[0][:5] == "start"
                                           and order[1] == "end " + order[0][-1]
                                           and order[2][:5] == "start")
        checks["light_call_not_held"] = measured["light_seconds"] < 3

        work = [["shell", {"command": "echo step %d" % n}] for n in range(30)]
        session = start([["subagent", {"agent": "capped", "description": "thirty steps",
                                       "prompt": "CALLS " + json.dumps(work)}]])
        finish(session)
        deadline = time.time() + 20
        while time.time() < deadline and not any(a["state"] == "handoff"
                                                 for a in agents(session)):
            time.sleep(0.5)
        measured["agents"] = [(a["agent_type"], a["state"]) for a in agents(session)]
        checks["cut_child_marked"] = ("capped", "handoff") in measured["agents"]
        child = agents(session)[0]["agent_id"]

        def warned():
            return sum(1 for messages in stub_host.SEEN if messages
                       and "RETURN NOW" in stub_host.text_of(messages[-1]))
        measured["warnings_first_run"] = warned()
        checks["capped_child_warned"] = measured["warnings_first_run"] == 1
        spent = len(states(child))
        send(session, [["subagent", {"agent": "capped", "description": "thirty steps",
                                     "sessionID": child,
                                     "prompt": "CALLS " + json.dumps(work)}]])
        finish(session)
        time.sleep(4)
        measured["child_calls"] = [spent, len(states(child))]
        checks["resume_gets_allowance"] = len(states(child)) > spent and warned() == 2

        session = start([["subagent", {"agent": "general", "description": "count",
                                       "prompt": GATED}]])
        finish(session)
        time.sleep(5)
        child = agents(session)[0]["agent_id"]
        data = harness.api(url, password, "get", "/api/session/%s/message" % child)
        replies = [m for m in data["data"] if m.get("type") == "assistant"]
        flags = []
        for path in glob.glob(os.path.join(config, "workforce", "flags.jsonl")):
            flags = [row for row in harness.read_json_lines(path)
                     if row.get("sessionID") == child]
        measured["child_replies"], measured["child_flags"] = len(replies), flags[:2]
        checks["child_order_is_gated"] = len(replies) == 2 and len(flags) == 1

        with open(os.path.join(root, "serve.log")) as handle:
            errors = [line.strip()[:300] for line in handle if line.startswith("owf.")]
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
        handle.write(json.dumps({"probe": "P50", "host": host, "checks": checks,
                                 "measured": measured, "problem": problem,
                                 "ran_at": time.strftime("%Y-%m-%dT%H:%M:%S%z")},
                                indent=1, sort_keys=True) + "\n")
    for name in sorted(checks):
        print("  %-42s %s" % (name, "PASS" if checks[name] else "FAIL"))
    if problem:
        print("problem: " + problem)
    return 0 if len(checks) == 8 and all(checks.values()) and not problem else 1


if __name__ == "__main__":
    sys.exit(main())
