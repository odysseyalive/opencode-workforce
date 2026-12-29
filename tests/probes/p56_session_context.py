#!/usr/bin/env python3
"""P56: what `ctx.session.context` returns after a compaction, in a fork, and after a revert, and
whether the juror can open the file that holds the session's cut items.

The juror is told whether it sees the whole session, and a missing run is held against a reply only
when it does (`owf/plugin/record.js`). A wrong "whole" is a wrong verdict, so each case is measured.

The model is a stub in this file, so it costs nothing and takes seconds. Writes
`tests/probes/evidence/p56_session_context.json`. Exits 2 when `opencode` is absent.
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

EVIDENCE = os.path.join(HERE, "evidence", "p56_session_context.json")
SUMMARY = "\n\n".join("%s\n- SUMMARY-MARK" % head for head in (
    "## Objective", "## Requirements", "## Decisions", "## Work State", "### Completed",
    "### Active", "### Blocked", "## Next Move", "## Relevant Files", "## Important Context"))
PLUGIN = """\
import fs from "node:fs";
export default { id: "owf.p56probe", async setup(ctx) {
  await ctx.tool.hook("execute.after", (event) => {
    fs.appendFileSync(process.env.OWF_P56_LOG, JSON.stringify({ call: event.id }) + "\\n");
  });
  void (async () => {
    for await (const event of ctx.event.subscribe({ types: ["session.execution.succeeded"] })) {
      const sessionID = event.data.sessionID;
      const line = { sessionID, info: await ctx.session.get({ sessionID }),
                     context: await ctx.session.context({ sessionID }) };
      fs.appendFileSync(process.env.OWF_P56_LOG, JSON.stringify(line) + "\\n");
    }
  })();
} };
"""


class Handler(stub.Handler):
    """The shared stub, and a summary in the shape the host checks a compaction for."""

    def do_POST(self):
        plain = stub.script
        def script(ask, everything):
            if ask.startswith("You MUST summarize"):
                return [], SUMMARY
            if ask.startswith("P56-OPEN "):
                path = ask.split()[1]
                seen = [mark for mark in ("LINE-3-END", "LINE-27-END", "Found 1 match")
                        if mark in everything]
                return [("read", {"path": path, "offset": 3, "limit": 25}),
                        ("grep", {"pattern": "LINE-40-END", "path": path})], "SEEN " + ",".join(seen)
            return plain(ask, everything)
        stub.script = script
        try:
            stub.Handler.do_POST(self)
        finally:
            stub.script = plain


def main():
    if not harness.host_version():
        sys.stderr.write("P56: opencode is not on PATH\n")
        return 2
    base = tempfile.mkdtemp(prefix="owf-p56-")
    model = stub.Model(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=model.serve_forever)
    thread.daemon = True
    thread.start()
    log, server, checks, problem = os.path.join(base, "log"), None, {}, None
    try:
        _, env = stub.prepare(base, model.server_port)
        env.update(OWF_P56_LOG=log, OWF_GATE="off", OWF_WORKLIST_CONTINUE="off")
        project = os.path.join(base, "project")
        plugin = os.path.join(project, ".opencode", "plugins", "p56")
        os.makedirs(plugin)
        with open(os.path.join(plugin, "index.js"), "w") as handle:
            handle.write(PLUGIN)
        with open(os.path.join(plugin, "package.json"), "w") as handle:
            handle.write('{"type": "module", "exports": "./index.js"}\n')
        server, url, password, _ = harness.start_server(project, env)

        def call(method, path, body=None):
            return (harness.api(url, password, method, path, body) or {}).get("data")

        def last(session):
            deadline = time.time() + 10
            while time.time() < deadline:
                rows = [r for r in harness.read_json_lines(log) if r.get("sessionID") == session]
                if rows:
                    return rows[-1]
                time.sleep(0.2)
            raise RuntimeError("no turn end was seen for " + session)

        def say(session, word):
            call("post", "/api/session/%s/prompt" % session,
                 {"text": "Run the command: echo RUN-%s . Then reply SAID-%s" % (word, word)})
            call("post", "/api/experimental/session/%s/wait" % session, {})
            time.sleep(0.5)
            return last(session)

        main_id = call("post", "/api/session", {})["id"]
        say(main_id, "ONE1")
        plain = say(main_id, "TWO2")
        # An output ends in a newline; the work list's own notes repeat only the request.
        everything = json.dumps(plain["context"])
        checks["a_later_turn_still_holds_the_earlier_runs"] = "RUN-ONE1\\n" in everything
        checks["a_user_message_carries_text_and_no_content"] = all(
            "content" not in m and m.get("text") for m in plain["context"] if m["type"] == "user")

        parts = [p["id"] for m in plain["context"] if m["type"] == "assistant"
                 for p in m["content"] if p["type"] == "tool"]
        hooked = [r["call"] for r in harness.read_json_lines(log) if r.get("call")]
        checks["a_call_has_one_id_in_the_hook_and_in_the_context"] = len(parts) == 2 and parts == hooked

        fork = call("post", "/api/session/%s/fork" % main_id, {})["id"]
        forked = say(fork, "FORK3")
        checks["a_fork_names_its_origin_in_the_session"] = (
            (forked["info"].get("fork") or {}).get("sessionID") == main_id)
        checks["a_fork_holds_a_copy_of_the_turns_before_it"] = "RUN-ONE1\\n" in json.dumps(
            forked["context"])

        users = [m["id"] for m in plain["context"] if m["type"] == "user"]
        call("post", "/api/session/%s/revert/stage" % main_id, {"messageID": users[-1]})
        call("post", "/api/session/%s/revert/commit" % main_id, {})
        reverted = say(main_id, "FOUR4")
        checks["a_revert_removes_the_turn"] = "RUN-TWO2\\n" not in json.dumps(
            reverted["context"])
        checks["a_revert_leaves_no_trace"] = not (
            set(m["type"] for m in reverted["context"]) - set(m["type"] for m in plain["context"])
            or "revert" in reverted["info"])

        call("post", "/api/session/%s/compact" % main_id, {})
        call("post", "/api/experimental/session/%s/wait" % main_id, {})
        time.sleep(1)
        compacted = say(main_id, "FIVE5")["context"]
        first = compacted[0]
        checks["a_compaction_comes_first_with_its_summary"] = (
            first["type"] == "compaction" and first.get("status") == "completed"
            and "SUMMARY-MARK" in first.get("summary", ""))
        checks["a_compaction_keeps_the_last_turn_as_text"] = "RUN-FOUR4" in (
            first.get("metadata") or {}).get("recent", "")
        checks["a_compaction_removes_every_message_before_it"] = (
            "RUN-ONE1\\n" not in json.dumps(compacted)
            and sum(m["type"] == "user" for m in compacted) == 1)

        path = os.path.join(project, ".opencode", "workforce", "jury", "s.record.txt")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as handle:
            for number in range(1, 41):
                handle.write("| %s LINE-%d-END\n" % ("x" * 1485, number))
        out = subprocess.check_output(
            ["opencode", "run", "--model", "stub/stub", "--agent", "owf-juror", "--archived",
             "--format", "json", "P56-OPEN " + path], cwd=project, env=env,
            stdin=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60).decode("utf-8")
        checks["the_juror_reads_25_long_lines_and_greps_the_file"] = (
            "SEEN LINE-3-END,LINE-27-END,Found 1 match" in out)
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
        json.dump({"probe": "P56", "host": harness.host_version(), "checks": checks,
                   "pass": passed, "problem": problem,
                   "ran_at": time.strftime("%Y-%m-%dT%H:%M:%S%z")}, handle, indent=2, sort_keys=True)
        handle.write("\n")
    for name in sorted(checks):
        print("%-50s %s" % (name, "ok" if checks[name] else "FAIL"))
    if problem:
        print("problem: %s" % problem)
    print("P56: %s" % ("OK" if passed else "FAILED"))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
