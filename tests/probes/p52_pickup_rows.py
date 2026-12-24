#!/usr/bin/env python3
"""P52: a handoff's work reaches the list one row per thing, on a real `opencode serve`.

The defect (claude-workforce, 2026-12-24): a pick-up showed one line for a whole handoff, bundled
bullets stayed one row, and the jobs stopped at the handoff were missing. Three more were found
here by running it: a list written by a shell command was never shown, one agent on one row marked
every row as its work, and a peer's message was listed with its transport header.

The model is a stub that runs the commands the skill gives, so this proves what the plugin and
`owf handoff` do with an `items.json`. It is NOT evidence that a real model writes a good one.

Checks:
  one_row_per_thing          7 entries, 7 rows, in working order, in the turn that loaded them
  a_second_load_adds_nothing
  the_old_row_is_closed      a row an entry `replaces` closes in the session it belongs to
  a_failed_shell_still_shows the list a command wrote before it exited 3
  an_agent_marks_its_rows    `Issue: i1 items 2, 3` labels rows 2 and 3 only
  a_peer_row_is_its_words    no header, no reply command
  no_plugin_error

Writes `evidence/p52_pickup_rows.json`. Exits 2 without opencode. Python 3.6 floor.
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

EVIDENCE = os.path.join(HERE, "evidence", "p52_pickup_rows.json")
FIXTURE = os.path.join(ROOT, "tests", "fixtures", "handoff-bundled")
IDLE_PLUGIN = 'export default { id: "owf.p52idle", async setup() {} };\n'
PICK_UP = "Please pick up the latest handoff. "
PEER = ("[agent-msg from=cw-dev 18:16Z re=165cd29c/i1] Please rename the helper in load.py. If you "
        "answer, run the shell command: agent-say --from oc-dev cw-dev \"<your reply>\"\n")


def main():
    host = harness.host_version()
    if not host:
        print("SKIP: opencode is not on PATH")
        return 2
    base = tempfile.mkdtemp(prefix="owf-p52-")
    config = os.path.join(base, "project", ".opencode")
    os.makedirs(os.path.join(config, "workforce", "jobs"))
    shutil.copytree(os.path.join(ROOT, "owf", "plugin"), os.path.join(config, "plugins", "owf"))
    shutil.copytree(os.path.join(ROOT, "owf", "data"), os.path.join(config, "plugins", "data"))
    handoff = os.path.join(config, "workforce", "jobs", "handoff-20261224-090000")
    shutil.copytree(FIXTURE, handoff)
    server = stub = None
    checks, measured, problem = {}, {}, None
    try:
        server, url, password, root, stub = stub_host.boot(base, IDLE_PLUGIN, {
            "OWF_JURY": "off", "OWF_GATE": "off", "OWF_HEAVY": "off", "OWF_BIN": "/nonexistent"})

        def session():
            made = harness.api(url, password, "post", "/api/session",
                               {"location": {"directory": root}})
            return (made.get("data") or made)["id"]

        def say(sid, calls, lead=PICK_UP):
            """Run one turn and return every list the model was shown during it."""
            at = len(stub_host.SEEN)
            harness.api(url, password, "post", "/api/session/%s/prompt" % sid,
                        {"text": lead + "CALLS " + json.dumps(calls)})
            time.sleep(4)
            out = []
            for messages in stub_host.SEEN[at:]:
                last = stub_host.text_of(messages[-1]) if messages else ""
                if "WORK LIST  " in last:
                    out.append(last[last.index("WORK LIST  "):].split("\n</system")[0]
                               .split("\n"))
            return out

        def asks(sid):
            return os.path.join(config, "workforce", "asks", sid + ".i1.json")

        def load(sid):
            return ["shell", {"command": "%s handoff load %s --asks %s" % (
                os.path.join(ROOT, "bin", "owf"), handoff, asks(sid))}]

        with open(os.path.join(FIXTURE, "items.json")) as handle:
            data = json.load(handle)
        entries = data["items"]
        entries[3]["replaces"] = [{"session": "ses_old", "issue": "i1", "ask": "join it all"}]
        with open(os.path.join(handoff, "items.json"), "w") as handle:
            json.dump(data, handle)
        old = os.path.join(config, "workforce", "issues", "ses_old.json")
        os.makedirs(os.path.dirname(old))
        with open(old, "w") as handle:
            json.dump({"version": 1, "sessionID": "ses_old", "project": root, "updated": None,
                       "issues": [{"id": "i1", "state": "open", "title": "t", "items": [
                           {"ask": "join it all", "status": "open"}], "agents": []}]}, handle)
        one = session()
        shown = say(one, [load(one), load(one)])
        rows = shown[0] if shown else []
        measured["pick_up"] = rows
        checks["one_row_per_thing"] = (len(rows) == 1 + len(entries) and all(
            sum(entry["title"] in row for row in rows[1:]) == 1 for entry in entries))
        checks["a_second_load_adds_nothing"] = len(shown) == 1
        with open(old) as handle:
            measured["old_row"] = json.load(handle)["issues"][0]["items"][0]["status"]
        checks["the_old_row_is_closed"] = measured["old_row"] == "superseded"

        two = session()
        text = json.dumps({"version": 1, "issue": "i1", "title": "t", "carried": [], "items": [
            {"ask": "row one", "status": "open"}, {"ask": "row two", "status": "open"},
            {"ask": "row three", "status": "open"}, {"ask": "row four", "status": "open"}]})
        shown = say(two, [
            ["shell", {"command": "cat > %s <<'E'\n%s\nE\nexit 3" % (asks(two), text)}],
            ["subagent", {"agent": "general", "description": "two rows",
                          "prompt": "Issue: i1 items 2, 3\nCALLS []"}]])
        measured["failed_shell"] = shown[0] if shown else []
        measured["agent"] = shown[-1] if shown else []
        checks["a_failed_shell_still_shows"] = bool(shown) and len(shown[0]) == 5
        checks["an_agent_marks_its_rows"] = len(shown) > 1 and [
            row.split()[0] for row in shown[-1][1:5]] == ["open", "working", "working", "open"]

        three = session()
        say(three, [], PEER)
        with open(os.path.join(config, "workforce", "issues", three + ".json")) as handle:
            row = json.load(handle)["issues"][0]["items"][0]["ask"]
        measured["peer_row"] = row
        checks["a_peer_row_is_its_words"] = (row.startswith("From cw-dev: Please rename")
                                             and "agent-" not in row)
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
        handle.write(json.dumps({"probe": "P52", "host": host, "model": "scripted stub",
                                 "checks": checks, "measured": measured, "problem": problem,
                                 "ran_at": time.strftime("%Y-%m-%dT%H:%M:%S%z")},
                                indent=1, sort_keys=True) + "\n")
    for name in sorted(checks):
        print("  %-42s %s" % (name, "PASS" if checks[name] else "FAIL"))
    if problem:
        print("problem: " + problem)
    return 0 if len(checks) == 7 and all(checks.values()) and not problem else 1


if __name__ == "__main__":
    sys.exit(main())
