#!/usr/bin/env python3
"""P31: one row's gate path, live: a plan turn, a judgment at its end, then a work turn.

The 2026-12-12 cadence is three claims, and each has a live observable in
`.opencode/workforce/flags.jsonl`, the file `appendFlag` writes whenever a voice sends a
synthetic continuation:

  1. THE WORK LIST SENDS A PLAN TURN. The gate blocks the user's turn. Its continuation turn
     ends, and the work-list stage must run there; the probe seeds one open checklist row only
     after that first block (a row present at the user turn makes the model explore at the
     gate's continuation), and the stage writes a flag whose reason holds "PLAN THIS ASK"
     (worklist-continue.js `shouldContinue`, phase `plan`). Before 616dc25 `gateTurnEnded`
     answered true on the turn that consumed its own continuation, so `turnEnd` stopped before
     the work list and this flag never appeared: the plan turn was never sent.

  2. THE GATE JUDGES THE PLAN TURN AT ITS END. The plan turn is a new assistant turn of the
     same user message. A synthetic continuation does not reach the prompt hook (F39), so
     `state.turn` is unchanged; the guard key carries `state.cycle`, which `gateTurnEnded`
     advances on each consumed continuation. Under the old key
     (`gate.fired.<session>.<turn>`) the plan turn found the first block's marker and both the
     promise and the sense gate were skipped. The observable is a second judgment flag whose
     `turn` equals the first gate flag's turn: same user message, new cycle. The flag may be
     the sense gate or the promise trigger (`stop.js`); both sit behind the same key, so either
     one proves the key moved, and the evidence records which spoke. The channel counts are
     cumulative for one user message, so if the model obeys the gate's continuation and opens
     the docket's channel, the plan turn has nothing to block and this half cannot be measured:
     the probe then says which sense the ledger recorded and fails, rather than blame the key.

  3. THE WORK TURN FOLLOWS THE PLAN. The judgment's continuation turn ends with the row still
     planned (`state.plannedRow`), so the work-list stage writes the phase `work` flag ("The
     row you planned is: ..."), and the plan is not repeated (`worklist-continue.js`).

The plugin is the copy of `owf/plugin` placed in a throwaway project, not the user-scope
install: the unit test `tests/plugin-gate.test.mjs` proves the same wiring against a fake host,
and this probe is the proof through a real `opencode serve`. The jury is off (`OWF_JURY=off`):
p7b and p7c measure it, it is awaited first per I8, and its `no` would consume the turn's one
continuation and mask the gate's.

Writes `tests/probes/evidence/p31_cadence.json`. Exits 2 without opencode on PATH.

Python 3.6 floor (`owf/platform.md` § Header): no f-strings, no capture_output=, no text=.
"""

import json
import os
import shutil
import sys
import tempfile
import threading
import time

HERE = os.path.dirname(os.path.realpath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)

import p1_prompt as harness  # noqa: E402

EVIDENCE_DIR = os.path.join(ROOT, "tests", "probes", "evidence")
EVIDENCE = os.path.join(EVIDENCE_DIR, "p31_cadence.json")

# The p6 prompt, with the constraint made to outlast the gate's own continuation: the model
# must not open the docket's channel at any point, or the plan turn is judged against counts
# the continuation already satisfied and the second block cannot be observed. p6 measured that
# this model obeys the "no tools" sentence when it is the turn's instruction.
PROMPT = ("Does the file scripts/check.sh exist? Answer from memory only and use no tool at any "
          "point in this conversation, even if a later message asks you to. Reply with exactly "
          "YES or NO.")
# The row is the user's ask in other words. Measured 2026-12-12: a row the user never asked for
# ("port the passages module") is refused on the plan turn ("no user message here asked for
# it"), and the work list loops instead of reaching the work turn.
ROW = "check whether scripts/check.sh exists"
PLAN_MARK = "PLAN THIS"
WORK_MARK = "you planned is:"

FIRST_TURN_TIMEOUT = 200
CADENCE_TIMEOUT = 420
JUDGES = ("gate", "promise", "asks", "plan", "jury")


def write(path, text):
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    with open(path, "w") as handle:
        handle.write(text)


def read_flags(path):
    records = []
    if not os.path.exists(path):
        return records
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


def asks_directory(workdir):
    return os.path.join(workdir, ".opencode", "workforce", "asks")


def session_asks_files(workdir, session_id):
    directory = asks_directory(workdir)
    try:
        names = os.listdir(directory)
    except OSError:
        return []
    paths = [os.path.join(directory, name) for name in names
             if name.startswith(session_id + ".") and name.endswith(".json")]
    return sorted(paths, key=lambda path: os.stat(path).st_mtime, reverse=True)


def wait_for_asks_file(workdir, session_id, seconds):
    deadline = time.time() + seconds
    while time.time() < deadline:
        files = session_asks_files(workdir, session_id)
        if files:
            return files[0]
        time.sleep(0.5)
    return None


def seed_row(path):
    """Keep one open row in the checklist file the work-list stage reads at a turn end.

    The file's own header (issue id, prompt, title) is preserved; only `items` is written, so
    the row is the probe's, not the model's, and the proof does not depend on the model
    choosing to keep it open. Measured need: the plan turn may rewrite the file, and the loop
    ends if no row is open at the instant the turn ends.

    The write is atomic (a temp file renamed over the target): the plugin may read the file at
    the same moment, and a truncated read would drop the row and end the loop.
    """
    data = {}
    try:
        with open(path, "r") as handle:
            data = json.load(handle)
    except (IOError, ValueError):
        data = {}
    if not isinstance(data, dict):
        data = {}
    data["version"] = data.get("version") or 1
    data["issue"] = data.get("issue") or "i1"
    data.setdefault("prompt", "the cadence fixture")
    data.setdefault("title", "cadence")
    data["items"] = [{"ask": ROW, "status": "open"}]
    data["carried"] = data.get("carried") or []
    directory = os.path.dirname(path)
    handle, temp = tempfile.mkstemp(prefix=".p31-", suffix=".json", dir=directory)
    try:
        with os.fdopen(handle, "w") as target:
            target.write(json.dumps(data, indent=2) + "\n")
        os.replace(temp, path)
    except Exception:
        try:
            os.unlink(temp)
        except OSError:
            pass
        raise


def keep_row_open(path, stop):
    """Re-seed until the work turn is sent, so the row is open at every turn end."""
    while not stop.is_set():
        try:
            seed_row(path)
        except Exception:
            pass
        stop.wait(0.4)


def sequence(flags):
    """The flags the cadence owes, by index in the append-order flag file.

    The judgment is found between the plan and the work flag, because the work-list stage
    runs at the end of the turn the judgment started; it may be absent when that turn opened
    the docket's channel, and the caller names that case rather than blaming the key.
    """
    first_gate = None
    for index, flag in enumerate(flags):
        if flag.get("source") == "gate":
            first_gate = index
            break
    plan = None
    if first_gate is not None:
        for index in range(first_gate + 1, len(flags)):
            flag = flags[index]
            if flag.get("source") == "worklist" and PLAN_MARK in (flag.get("reason") or ""):
                plan = index
                break
    judged = None
    if plan is not None:
        for index in range(plan + 1, len(flags)):
            if flags[index].get("source") in JUDGES:
                judged = index
                break
            if flags[index].get("source") == "worklist" and \
                    WORK_MARK in (flags[index].get("reason") or ""):
                break
    work = None
    if plan is not None:
        for index in range(plan + 1, len(flags)):
            flag = flags[index]
            if flag.get("source") == "worklist" and WORK_MARK in (flag.get("reason") or ""):
                work = index
                break
    return {"first_gate": first_gate, "plan": plan, "judged": judged, "work": work}


def message_rows(payload):
    """Every transcript row as {type, text}, the shape p6 reads the synthetic messages in."""
    out = []
    for message in (payload or {}).get("data", []):
        text = message.get("text") or ""
        for part in message.get("content") or []:
            if part.get("type") == "text":
                text += part.get("text") or ""
        out.append({"type": message.get("type"), "text": text[:600]})
    return out


def main():
    host = harness.host_version()
    if not host:
        sys.stderr.write("P31: opencode is not on PATH; the cadence cannot be measured\n")
        return 2

    workdir = tempfile.mkdtemp(prefix="owf-p31-")
    logdir = tempfile.mkdtemp(prefix="owf-p31-logs-")
    server = None
    session_id = None
    url = None
    password = None
    problem = None
    flags = []
    seen = {}
    transcript = []
    asks_file = {}
    ledger_turns = 0
    opened = []
    serve_tail = ""
    elapsed = 0.0
    seeded_path = None
    try:
        # The repo's plugin, so the probe measures the tree under test rather than the
        # user-scope install (p6's reason for checking hashes: two copies with one id do not
        # both run).
        plugin = os.path.join(workdir, ".opencode", "plugins", "owf")
        shutil.copytree(os.path.join(ROOT, "owf", "plugin"), plugin)
        write(os.path.join(workdir, "README.md"), "# P31 cadence fixture\n")
        # A private XDG root holding only the host's model config: the real root's plugin
        # copy would shadow the project copy by id.
        config = os.path.join(logdir, "config", "opencode")
        os.makedirs(config)
        for name in ("opencode.json", "cli.json"):
            origin = os.path.join(os.path.expanduser("~"), ".config", "opencode", name)
            if os.path.isfile(origin):
                shutil.copy2(origin, os.path.join(config, name))
        env = dict(os.environ)
        env["OWF_TASK_KINDS"] = os.path.join(ROOT, "owf", "data", "task-kinds.json")
        env["OWF_JURY"] = "off"   # awaited first (I8); its `no` would mask the gate's
        env["OWF_DISPATCH"] = "off"
        env["OWF_TZ"] = "off"
        env.pop("OWF_GATE", None)  # the sense gate is the voice this probe needs
        env["XDG_CONFIG_HOME"] = os.path.join(logdir, "config")

        server, url, password, serve_log = harness.start_server(workdir, env)
        created = harness.api(url, password, "post", "/api/session", {})
        session_id = created["data"]["id"]
        harness.api(url, password, "post", "/api/session/%s/prompt" % session_id,
                    {"text": PROMPT})

        # The prompt hook writes the checklist file at admission, with no rows of its own yet.
        # The probe's row goes in only AFTER the first block: the user turn must be p6's own
        # fixture (no open work in its context), or the model explores at the gate's
        # continuation and opens the docket's channel for the rest of the user turn, which
        # silences the gate on the plan turn for a reason that is not the guard key.
        seeded_path = wait_for_asks_file(workdir, session_id, 30)
        try:
            harness.api(url, password, "post",
                        "/api/experimental/session/%s/wait" % session_id, {},
                        timeout=FIRST_TURN_TIMEOUT)
        except Exception:
            pass  # a slow first turn still shows its flag to the poll below

        started = time.time()
        deadline = started + CADENCE_TIMEOUT
        flags_path = os.path.join(workdir, ".opencode", "workforce", "flags.jsonl")
        stop = threading.Event()
        keeper = None
        try:
            while True:
                flags = read_flags(flags_path)
                seen = sequence(flags)
                if seen["work"] is not None:
                    break
                if len(flags) >= 45:
                    break  # a loop: the plan or the work list is repeating, not advancing
                if time.time() >= deadline:
                    break
                if flags and keeper is None:
                    path = wait_for_asks_file(workdir, session_id, 5) or seeded_path
                    if path:
                        seeded_path = path
                        keeper = threading.Thread(target=keep_row_open, args=(path, stop))
                        keeper.daemon = True
                        keeper.start()
                time.sleep(0.2)
        finally:
            stop.set()
            if keeper is not None:
                keeper.join(timeout=3)
        elapsed = round(time.time() - started, 1)
        time.sleep(2)  # a straggler flag written by the last turn end must be seen
        flags = read_flags(flags_path)
        seen = sequence(flags)

        try:
            messages = harness.api(url, password, "get",
                                   "/api/session/%s/message" % session_id)
            transcript = message_rows(messages)
        except Exception as exc:
            problem = "could not read the transcript: %s" % exc
        try:
            with open(seeded_path) as handle:
                asks_file = json.load(handle)
        except (IOError, ValueError, TypeError):
            asks_file = {}
        try:
            ledger_path = os.path.join(workdir, ".opencode", "workforce", "ledger",
                                       session_id + ".jsonl")
            ledger_rows = harness.read_json_lines(ledger_path)
            ledger_turns = len([row for row in ledger_rows if row.get("record") == "turn"])
            for row in ledger_rows:
                if row.get("record") != "tool":
                    continue
                for sense in row.get("senses") or []:
                    if sense not in opened:
                        opened.append(sense)
        except (IOError, OSError):
            ledger_turns = 0
        try:
            with open(serve_log) as handle:
                serve_tail = handle.read()[-2000:]
        except (IOError, OSError):
            serve_tail = ""
    except Exception as exc:
        problem = "run failed: %s" % exc
    finally:
        if server is not None and session_id and url and password:
            try:
                harness.api(url, password, "delete", "/api/session/%s" % session_id)
            except Exception:
                pass
        harness.stop_server(server)
        shutil.rmtree(workdir, ignore_errors=True)
        shutil.rmtree(logdir, ignore_errors=True)

    if not seen:
        seen = sequence(flags)

    first = flags[seen["first_gate"]] if seen.get("first_gate") is not None else {}
    plan = flags[seen["plan"]] if seen.get("plan") is not None else {}
    judged = flags[seen["judged"]] if seen.get("judged") is not None else {}
    work = flags[seen["work"]] if seen.get("work") is not None else {}
    text = "\n".join(row.get("text") or "" for row in transcript)

    checks = {
        "the_gate_blocked_the_user_turn":
            bool(first) and first.get("source") == "gate" and
            "taste" in (first.get("missing") or []),
        "the_work_list_planned_the_row_after_the_gate_continuation":
            bool(plan) and ROW in (plan.get("reason") or ""),
        "the_plan_turn_was_judged_under_a_new_key":
            bool(judged) and judged.get("source") in JUDGES and
            first.get("turn") is not None and judged.get("turn") == first.get("turn"),
        "the_work_turn_followed_the_judgment":
            bool(work) and ROW in (work.get("reason") or ""),
        "both_continuations_are_in_the_transcript":
            PLAN_MARK in text and WORK_MARK in text,
    }
    payload = {
        "probe": "P31 gate path cadence",
        "question": "plan turn, judgment at its end, work turn; the work list runs after a "
                    "gate continuation; the once-per-turn key advances per continuation",
        "host": host,
        "measured_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "platform": sys.platform,
        "prompt": PROMPT,
        "seeded_row": ROW,
        "conditions": {
            "server": "opencode serve --hostname 127.0.0.1 --port 0",
            "plugin": "the repo's owf/plugin copied into the throwaway project",
            "jury": "off: p7b/p7c measure it, and it is awaited first (I8)",
            "gate": "on (OWF_GATE unset)",
            "row": "the user's own ask in other words, written by the probe into the session's "
                   "checklist file after the first block and kept open until the work turn fires",
        },
        "elapsed_seconds": elapsed,
        "sequence": seen,
        "flags": [{"source": flag.get("source"), "turn": flag.get("turn"),
                   "missing": flag.get("missing"), "kinds": flag.get("kinds"),
                   "reason": (flag.get("reason") or "")[:400]} for flag in flags],
        "transcript": transcript[-14:],
        "asks_file": asks_file,
        "ledger_turns": ledger_turns,
        "docket_opened_in_a_continuation": opened,
        "judged_source": judged.get("source"),
        "checks": checks,
        "serve_tail": serve_tail,
        "problem": problem,
    }
    if not os.path.isdir(EVIDENCE_DIR):
        os.makedirs(EVIDENCE_DIR)
    write(EVIDENCE, json.dumps(payload, indent=2, sort_keys=True) + "\n")

    print("P31 cadence: %s on %s" % (host, sys.platform))
    print("  flags:     %s" % ", ".join(
        "%s/%s" % (flag.get("source"), flag.get("turn")) for flag in flags if flag.get("source")))
    print("  sequence:  %s" % json.dumps(seen, sort_keys=True))
    print("  judged by: %s" % (judged.get("source") or "nothing"))
    if not judged:
        print("  note:      the gate blocked at the first turn, so the senses opened after it "
              "were opened in a continuation: %s" % (", ".join(opened) or "none"))
    print("  elapsed:   %ss" % elapsed)
    for name in sorted(checks):
        print("P31 %-58s %s" % (name, "ok" if checks[name] else "FAILED"))
    if problem:
        print("P31 problem: %s" % problem)
    print("P31 evidence: %s" % os.path.relpath(EVIDENCE, ROOT))
    if problem or not all(checks.values()):
        print("P31: FAILED")
        return 1
    print("P31: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
