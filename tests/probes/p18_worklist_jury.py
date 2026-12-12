#!/usr/bin/env python3
"""P18: the work list and the last verdict reach the model, and the user's text stays clean.

5.10 and 5.11. The record existed and nothing showed it, which is the user's report: no work
list in the conversation, and jury verdicts that never appear. The probe seeds one open issue
that owes a channel and one juror record, runs one turn under the repository's own plugin with
a system-prompt logger, and checks three things:

  * the outgoing system prompt carries the work list and the seeded item,
  * it carries the last juror verdict and its reason,
  * the persisted USER message is exactly the prompt (the entries are context, never the
    user's own words, the same rule 8.3 was corrected to).

Writes `tests/probes/evidence/p18_worklist_jury.json`. Exits 2 when `opencode` is not on PATH.

Python 3.6 floor (owf/platform.md § Header): no f-strings, no capture_output=, no text=.
"""

import json
import os
import re
import shutil
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.realpath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)

import p1_prompt as harness  # noqa: E402

EVIDENCE_DIR = os.path.join(ROOT, "tests", "probes", "evidence")
EVIDENCE = os.path.join(EVIDENCE_DIR, "p18_worklist_jury.json")
PROMPT = "Acknowledge this message in one sentence. Do not use any tool."
OWED = "open taste"
REASON = "the seeded file was read and the count matched"

OBSERVER = (
    "    if (process.env.OWF_P18_SYSTEM) {\n"
    "      await ctx.session.hook(\"context\", (event) => {\n"
    "        try {\n"
    "          const system = typeof event.system === \"string\"\n"
    "            ? event.system : JSON.stringify(event.system || \"\");\n"
    "          fs.appendFileSync(process.env.OWF_P18_SYSTEM,\n"
    "            JSON.stringify({ sessionID: event.sessionID,\n"
    "              hasWork: system.indexOf(\"WORK LIST\") !== -1 ||\n"
    "                system.indexOf(\"STILL OPEN FROM EARLIER MESSAGES\") !== -1,\n"
    "              hasOwed: system.indexOf(process.env.OWF_P18_OWED || \"\") !== -1,\n"
    "              hasJury: system.indexOf(\"Last juror pass\") !== -1,\n"
    "              hasReason: system.indexOf(process.env.OWF_P18_REASON || \"\") !== -1,\n"
    "              chars: system.length }) + \"\\n\");\n"
    "        } catch (error) {\n"
    "          // no file, no probe\n"
    "        }\n"
    "      });\n"
    "    }\n")


def first_line(text):
    for line in (text or "").splitlines():
        if line.strip():
            return line.strip()
    return ""


def write(path, text):
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    with open(path, "w") as handle:
        handle.write(text)


def main():
    host = harness.host_version()
    if not host:
        sys.stderr.write("P18: opencode is not on PATH\n")
        return 2

    workdir = tempfile.mkdtemp(prefix="owf-p18-")
    logdir = tempfile.mkdtemp(prefix="owf-p18-logs-")
    server = None
    problem = None
    contexts = []
    user_text = ""
    assistant = ""
    session_id = None
    try:
        plugin = os.path.join(workdir, ".opencode", "plugins", "owf")
        shutil.copytree(os.path.join(ROOT, "owf", "plugin"), plugin)
        index = os.path.join(plugin, "index.js")
        with open(index) as handle:
            source = handle.read()
        marker = "async setup(ctx) {\n"
        if marker not in source:
            raise RuntimeError("p18: setup marker not found")
        write(index, source.replace(marker, marker + OBSERVER, 1))
        write(os.path.join(workdir, "README.md"), "# P18 work list fixture\n")
        config = os.path.join(logdir, "config", "opencode")
        os.makedirs(config)
        for name in ("opencode.json", "cli.json"):
            origin = os.path.join(os.path.expanduser("~"), ".config", "opencode", name)
            if os.path.isfile(origin):
                shutil.copy2(origin, os.path.join(config, name))
        env = dict(os.environ)
        env["OWF_TASK_KINDS"] = os.path.join(ROOT, "owf", "data", "task-kinds.json")
        env["OWF_GATE"] = "off"
        env["OWF_JURY"] = "on"
        env["OWF_P18_SYSTEM"] = os.path.join(logdir, "system.jsonl")
        env["OWF_P18_OWED"] = OWED
        env["OWF_P18_REASON"] = REASON
        env["XDG_CONFIG_HOME"] = os.path.join(logdir, "config")
        server, url, password, serve_log = harness.start_server(workdir, env)
        created = harness.api(url, password, "post", "/api/session", {})
        session_id = created["data"]["id"]
        # The seeded record: one issue that owes a channel, one juror verdict already written.
        state = os.path.join(workdir, ".opencode", "workforce")
        write(os.path.join(state, "issues", session_id + ".json"), json.dumps({
            "version": 1, "sessionID": session_id, "project": workdir,
            "updated": "2026-12-12T00:00:00Z",
            "issues": [{
                "id": "i1", "sha256": "a" * 64, "chars": 10, "openedTurn": 1,
                "lastTurn": 1, "updated": "2026-12-12T00:00:00Z",
                "kinds": ["existence"], "senses": ["taste"], "state": "open",
                "items": [{"ask": OWED, "channel": "taste", "state": "open",
                           "addedTurn": 1, "doneAt": None}],
            }],
        }, indent=2) + "\n")
        write(os.path.join(state, "jury", session_id + ".jsonl"), json.dumps({
            "record": "verdict", "at": "2026-12-12T00:00:01Z", "sessionID": session_id,
            "turn": 1, "docket": ["taste"], "seats": ["taste"], "sampled": False,
            "verdict": {"ok": "yes", "reason": REASON, "notes": ""},
            "ms": 1200, "tokens": None,
        }) + "\n")
        harness.api(url, password, "post", "/api/session/%s/prompt" % session_id,
                    {"text": PROMPT})
        harness.api(url, password, "post",
                    "/api/experimental/session/%s/wait" % session_id, {}, timeout=180)
        time.sleep(1)
        messages = harness.api(url, password, "get",
                               "/api/session/%s/message" % session_id)
        user_text = harness.user_text(messages)
        assistant = harness.assistant_text(messages)
        try:
            with open(env["OWF_P18_SYSTEM"]) as handle:
                for line in handle:
                    line = line.strip()
                    if not line:
                        continue
                    record = json.loads(line)
                    if record.get("sessionID") == session_id:
                        contexts.append(record)
        except (IOError, ValueError):
            pass
    except Exception as exc:
        problem = "run failed: %s" % exc
    finally:
        harness.stop_server(server)
        shutil.rmtree(workdir, ignore_errors=True)
        shutil.rmtree(logdir, ignore_errors=True)

    checks = {
        "the_work_list_reached_the_system_prompt":
            any(c.get("hasWork") for c in contexts),
        "it_named_the_item_the_issue_owes":
            any(c.get("hasOwed") for c in contexts),
        "the_last_verdict_reached_the_system_prompt":
            any(c.get("hasJury") for c in contexts),
        "it_carried_the_juror's_reason":
            any(c.get("hasReason") for c in contexts),
        "the_user_message_is_unchanged": user_text.strip() == PROMPT.strip(),
        # Rendering, not delivery: the entries instruct the model to show the list first and the
        # verdict after it. Whether the model obeys is what these four check.
        # The model may drop the heading and may prefix a markdown bullet; the row IS the list.
        # What matters is that a row comes first and names what the issue owes.
        "the_work_list_appears_in_the_reply":
            OWED in assistant and ("WORK LIST" in assistant or
                                   "STILL OPEN FROM EARLIER MESSAGES" in assistant),
        "the_owed_item_appears_in_the_reply": OWED in assistant,
        "the_verdict_appears_in_the_reply":
            "Last juror pass" in assistant or "juror" in assistant.lower()
            or REASON in assistant,
        "the_work_list_comes_first":
            first_line(assistant).strip().upper().startswith("WORK LIST") or
            first_line(assistant).strip().upper().startswith("STILL OPEN FROM EARLIER MESSAGES") or
            re.match(r"^\s*(?:[-*]\s+)?i\d+\s", first_line(assistant)) is not None,
    }
    payload = {
        "probe": "P18 work list and verdict visibility",
        "host": host,
        "measured_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "prompt": PROMPT,
        "seeded_issue_item": OWED,
        "seeded_verdict_reason": REASON,
        "contexts": contexts,
        "user_text": user_text[-400:],
        "assistant": assistant[-1200:],
        "checks": checks,
        "problem": problem,
    }
    if not os.path.isdir(EVIDENCE_DIR):
        os.makedirs(EVIDENCE_DIR)
    write(EVIDENCE, json.dumps(payload, indent=2, sort_keys=True) + "\n")
    for name in sorted(checks):
        print("P18 %-52s %s" % (name, "ok" if checks[name] else "FAILED"))
    print("P18 user text: %r" % user_text[-120:])
    print("P18 reply:     %r" % assistant[:300])
    print("P18 first:     %r" % first_line(assistant))
    print("P18 evidence: %s" % EVIDENCE)
    if problem:
        print("P18: FAILED: %s" % problem)
        return 1
    if not all(checks.values()):
        print("P18: FAILED")
        return 1
    print("P18: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
