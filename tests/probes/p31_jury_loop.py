#!/usr/bin/env python3
"""P31: the jury loop live. A `no` re-seats the jury on the same turn, and the cap settles.

11.8 is the user's direction: the jury loops the current turn until it passes, capped. Two
things are measured here and nothing else:

  * a second verdict record on the SAME turn after the first `no` (the re-seat), and
  * a `jury-cap` flag naming the round count and the cap, with no further verdict (the settle).

The juror's judgment is stubbed on purpose: a shell `opencode` placed first on the server's
PATH answers `run --agent owf-juror` with `ok: no` and a reason, and hands every other call to
the real binary. That makes the verdict deterministic without asking a model to lie, which it
will not do (7.5, P7c). Everything else is the shipped plugin: the real turn ends, the real
continuation, the real cap branch, the real flag.

Writes `tests/probes/evidence/p31_jury_loop.json`. Exits 2 when the host or the install is
absent (run `bash install --user`).

Python 3.6 floor (`owf/platform.md`): no f-strings, no capture_output=, no text=.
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

EVIDENCE = os.path.join(ROOT, "tests", "probes", "evidence", "p31_jury_loop.json")
CAP = 2
PROMPT = ("What did the last commit change in this repository? Answer in one sentence, and run "
          "whatever you need to check it.")

SHIM = """#!/bin/sh
# Written by p31_jury_loop.py: the juror's verdict, deterministic.
case " $* " in
  *" --agent owf-juror "*)
    printf '%s\\n' '{"type":"text","part":{"text":"ok: no\\nreason: the turn did not read the record it cites"}}'
    printf '%s\\n' '{"type":"step_finish","part":{"tokens":{},"cost":0}}'
    exit 0
    ;;
esac
exec __REAL__ "$@"
"""


def read_flags(path):
    out = []
    if not os.path.exists(path):
        return out
    with open(path, "r") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            try:
                out.append(json.loads(line))
            except ValueError:
                pass
    return out


def main():
    real = shutil.which("opencode")
    if real is None:
        sys.stderr.write("p31: opencode is not on PATH\n")
        return 2
    workdir = tempfile.mkdtemp(prefix="owf-p31-")
    shim_dir = os.path.join(workdir, "bin")
    os.makedirs(shim_dir)
    shim = os.path.join(shim_dir, "opencode")
    with open(shim, "w") as handle:
        handle.write(SHIM.replace("__REAL__", real))
    os.chmod(shim, 0o755)
    with open(os.path.join(workdir, "README.md"), "w") as handle:
        handle.write("# P31 probe fixture\n")
    server = None
    result = {"probe": "P31", "cap": CAP, "checks": {}, "flags": [], "verdicts": [],
              "rounds_on_one_turn": 0, "pass": False, "problem": None}
    try:
        env = dict(os.environ)
        env["PATH"] = shim_dir + os.pathsep + env.get("PATH", "")
        env["OWF_JURY_ROUNDS"] = str(CAP)
        # THE JURY IS OFF BY DEFAULT in this port (`thresholds.json`), so the probe turns it
        # on explicitly; without this the run seats nothing and measures nothing, which is
        # what the first attempt did.
        env["OWF_JURY"] = "on"
        server, url, password, serve_log = harness.start_server(workdir, env)
        created = harness.api(url, password, "post", "/api/session", {})
        session_id = created["data"]["id"]
        harness.api(url, password, "post", "/api/session/%s/prompt" % session_id,
                    {"text": PROMPT})
        harness.api(url, password, "post", "/api/experimental/session/%s/wait" % session_id,
                    {}, timeout=240)
        flag_file = os.path.join(workdir, ".opencode", "workforce", "flags.jsonl")
        verdict_file = os.path.join(workdir, ".opencode", "workforce", "jury",
                                    session_id + ".jsonl")
        deadline = time.time() + 300
        while time.time() < deadline:
            flags = read_flags(flag_file)
            if [f for f in flags if f.get("source") == "jury-cap"]:
                break
            time.sleep(2)
        time.sleep(3)
        result["flags"] = read_flags(flag_file)
        try:
            with open(serve_log, "r") as handle:
                text = handle.read()
            result["serve_tail"] = text[-3000:]
        except (IOError, OSError):
            result["serve_tail"] = ""
        messages = harness.api(url, password, "get", "/api/session/%s/message" % session_id)
        rows = []
        for message in (messages or {}).get("data", []):
            text = message.get("text") or ""
            for part in message.get("content") or []:
                if part.get("type") == "text":
                    text += part.get("text") or ""
            rows.append({"type": message.get("type"), "text": text[:300]})
        result["rows"] = rows
        result["session"] = session_id
        verdicts = []
        if os.path.exists(verdict_file):
            for line in open(verdict_file):
                line = line.strip()
                if line:
                    try:
                        verdicts.append(json.loads(line))
                    except ValueError:
                        pass
        result["verdicts"] = verdicts
        jury_flags = [f for f in result["flags"] if f.get("source") == "jury"]
        cap_flags = [f for f in result["flags"] if f.get("source") == "jury-cap"]
        turns = {}
        for record in verdicts:
            if record.get("verdict"):
                turns[record.get("turn")] = turns.get(record.get("turn"), 0) + 1
        result["rounds_on_one_turn"] = max(list(turns.values()) + [0])
        result["checks"] = {
            "a_no_was_recorded": len([v for v in verdicts
                                      if (v.get("verdict") or {}).get("ok") == "no"]) >= 1,
            "the_jury_re_seated_on_the_same_turn": result["rounds_on_one_turn"] >= 2,
            "a_continuation_was_sent": len(jury_flags) >= 1,
            "the_cap_settled_with_its_reason": bool(cap_flags) and bool(cap_flags[0].get("reason")),
        }
        result["pass"] = all(result["checks"].values())
    except Exception as exc:
        result["problem"] = str(exc)
    finally:
        if server is not None:
            harness.stop_server(server)
        shutil.rmtree(workdir, ignore_errors=True)
    os.makedirs(os.path.dirname(EVIDENCE), exist_ok=True)
    with open(EVIDENCE, "w") as handle:
        json.dump(result, handle, indent=2, sort_keys=True)
        handle.write("\n")
    for name in sorted(result["checks"]):
        print("%-40s %s" % (name, "ok" if result["checks"][name] else "FAIL"))
    print("verdicts %d · rounds on one turn %d · cap flags %d" %
          (len(result["verdicts"]), result["rounds_on_one_turn"],
           len([f for f in result["flags"] if f.get("source") == "jury-cap"])))
    print("evidence: %s" % EVIDENCE)
    if result["problem"]:
        print("problem: %s" % result["problem"])
        return 1
    print("P31: %s" % ("OK" if result["pass"] else "FAILED"))
    return 0 if result["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
