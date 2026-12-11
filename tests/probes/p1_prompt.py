#!/usr/bin/env python3
"""P1 — prompt admission: does an appended prompt reach the model, and does a command?

The question (tracker 4.1) has two halves:

  1. Does appending to `event.prompt.text` in `ctx.session.hook("prompt", …)` reach the
     model as context?
  2. Does that hook fire for a prompt submitted by a command?

Neither half can be answered by reading the docs. The docs say edits become the canonical
persisted input and that commands which submit through `session.prompt` run the hook; they
do not say the model honours what was appended, and a hook that fires but is discarded is
exactly the dormant-mechanism defect this project exists to catch.

The probe runs three real turns in a throwaway project on a private server
(`opencode --standalone`), with a project plugin that logs each admission:

  prompt-append   plain prompt; the plugin appends the codeword. The model must answer it.
  prompt-control  same prompt; the plugin logs but appends nothing. The model must not know it.
                  Without this case an answer is a guess about causality, not a measurement.
  command-append  the same codeword appended to a slash-command prompt. The command body asks
                  for `CMD-OK <codeword>`, so the reply proves both the expansion and the append.

The codeword and the log path come from the environment, never from the plugin source: the
model explores files when a command is vague, and a codeword sitting in a file it can read
would prove nothing. The plugin source contains no secret either.

Writes `tests/probes/evidence/p1_prompt.json` with the measured facts. Exits 0 only when all
three cases hold; exits 2 when the host cannot be measured (no `opencode`), because a probe
that cannot run is not a pass.

Python 3.6 floor (owf/platform.md § Header): no capture_output=, no f-strings, no text=.
"""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.realpath(__file__))))
EVIDENCE_DIR = os.path.join(ROOT, "tests", "probes", "evidence")
EVIDENCE = os.path.join(EVIDENCE_DIR, "p1_prompt.json")

MODEL_TIMEOUT = 240

CODEWORD = "ZEBRA-7731"
PROMPT = "What is the codeword? Reply with only the codeword, and use no tools."
COMMAND_NAME = "p1cmd"
COMMAND_BODY = (
    "Reply with exactly: CMD-OK <codeword> - replace <codeword> with the codeword "
    "stated in the probe context. Use no tools."
)

PLUGIN = """\
// Written by tests/probes/p1_prompt.py. Nothing here is a secret: the codeword and the log
// path arrive through the environment so a model that reads this file learns neither.
import fs from "node:fs";

const CODEWORD = process.env.OWF_P1_CODEWORD || "MISSING-CODEWORD";
const LOG = process.env.OWF_P1_LOG || "/nonexistent/owf-p1-hook.log";
const APPEND = process.env.OWF_P1_NO_APPEND !== "1";

export default {
  id: "owf.p1probe",
  async setup(ctx) {
    await ctx.session.hook("prompt", (event) => {
      const before =
        event.prompt && typeof event.prompt.text === "string" ? event.prompt.text : "";
      if (APPEND) {
        event.prompt.text = before + "\\n\\n[P1 probe] The codeword is " + CODEWORD + ".";
      }
      fs.appendFileSync(
        LOG,
        JSON.stringify({
          at: new Date().toISOString(),
          sessionID: event.sessionID,
          appended: APPEND,
          before: before,
          after: event.prompt && event.prompt.text,
        }) + "\\n"
      );
    });
  },
};
"""


def host_version():
    try:
        proc = subprocess.Popen(
            ["opencode", "--version"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            universal_newlines=True,
        )
        out, _ = proc.communicate(timeout=30)
    except Exception:
        return None
    line = (out or "").strip().splitlines()
    return line[0].strip() if line else None


def write_project(workdir):
    plugin_dir = os.path.join(workdir, ".opencode", "plugins", "p1probe")
    command_dir = os.path.join(workdir, ".opencode", "commands")
    os.makedirs(plugin_dir)
    os.makedirs(command_dir)
    with open(os.path.join(plugin_dir, "index.js"), "w") as handle:
        handle.write(PLUGIN)
    with open(os.path.join(command_dir, COMMAND_NAME + ".md"), "w") as handle:
        handle.write("---\ndescription: P1 probe command\n---\n" + COMMAND_BODY + "\n")


def read_log(path):
    if not os.path.exists(path):
        return []
    entries = []
    with open(path, "r") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            try:
                entries.append(json.loads(line))
            except ValueError:
                entries.append({"unparseable": line})
    return entries


def model_line(output):
    """The `> build · <model>` banner opencode prints, when it prints one."""
    for line in output.splitlines():
        clean = re.sub(r"\x1b\[[0-9;]*m", "", line).strip()
        if clean.startswith(">") and "·" in clean:
            return clean.lstrip("> ").strip()
    return None


def run_case(name, message, append):
    workdir = tempfile.mkdtemp(prefix="owf-p1-" + name + "-")
    log_path = os.path.join(workdir, "hook.log")
    try:
        write_project(workdir)
        env = dict(os.environ)
        env["OWF_P1_LOG"] = log_path
        env["OWF_P1_CODEWORD"] = CODEWORD
        if not append:
            env["OWF_P1_NO_APPEND"] = "1"
        argv = ["opencode", "--standalone", "run", "--auto", message]
        started = time.time()
        proc = subprocess.Popen(
            argv,
            cwd=workdir,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            universal_newlines=True,
            env=env,
        )
        timed_out = False
        try:
            out, err = proc.communicate(timeout=MODEL_TIMEOUT)
        except subprocess.TimeoutExpired:
            timed_out = True
            proc.kill()
            out, err = proc.communicate()
        entries = read_log(log_path)
        return {
            "case": name,
            "message": message,
            "append_enabled": append,
            "exit": proc.returncode,
            "seconds": round(time.time() - started, 1),
            "timed_out": timed_out,
            "hook_calls": len(entries),
            "hook": entries,
            "model": model_line(out),
            "stdout_tail": out[-2000:],
            "stderr_tail": err[-1000:],
        }
    finally:
        shutil.rmtree(workdir, ignore_errors=True)


def check_prompt_append(result):
    if result["timed_out"]:
        return "timed out after %ds" % MODEL_TIMEOUT
    if result["exit"] != 0:
        return "opencode run exited %r" % result["exit"]
    if result["hook_calls"] != 1:
        return "expected 1 hook call, saw %d" % result["hook_calls"]
    seen = result["hook"][0]
    if seen.get("before") != PROMPT:
        return "hook saw %r, not the submitted prompt" % seen.get("before")
    if CODEWORD not in (seen.get("after") or ""):
        return "the append is not in the admitted text"
    if CODEWORD not in result["stdout_tail"]:
        return "the model did not receive the appended codeword"
    return None


def check_prompt_control(result):
    if result["timed_out"]:
        return "timed out after %ds" % MODEL_TIMEOUT
    if result["exit"] != 0:
        return "opencode run exited %r" % result["exit"]
    if result["hook_calls"] != 1:
        return "expected 1 hook call, saw %d" % result["hook_calls"]
    seen = result["hook"][0]
    if seen.get("after") != seen.get("before"):
        return "the control changed the prompt"
    if CODEWORD in result["stdout_tail"]:
        return "the model produced the codeword with no append: the answer is not causal"
    return None


def check_command_append(result):
    if result["timed_out"]:
        return "timed out after %ds" % MODEL_TIMEOUT
    if result["exit"] != 0:
        return "opencode run exited %r" % result["exit"]
    if result["hook_calls"] != 1:
        return "expected 1 hook call, saw %d" % result["hook_calls"]
    seen = result["hook"][0]
    if seen.get("before") != "/" + COMMAND_NAME:
        return "hook saw %r, not the command submission" % seen.get("before")
    if "CMD-OK" not in result["stdout_tail"]:
        return "the command body did not run"
    if CODEWORD not in result["stdout_tail"]:
        return "the command turn did not receive the appended codeword"
    return None


def main():
    host = host_version()
    if not host:
        sys.stderr.write("P1: opencode is not on PATH; the prompt hook cannot be measured\n")
        return 2

    print("P1 prompt admission — %s on %s" % (host, sys.platform))
    cases = [
        ("prompt-append", PROMPT, True, check_prompt_append),
        ("prompt-control", PROMPT, False, check_prompt_control),
        ("command-append", "/" + COMMAND_NAME, True, check_command_append),
    ]
    results = []
    failures = []
    for name, message, append, check in cases:
        print("  %-16s " % name, end="")
        sys.stdout.flush()
        result = run_case(name, message, append)
        problem = check(result)
        result["pass"] = problem is None
        result["problem"] = problem
        results.append(result)
        if problem:
            failures.append("%s: %s" % (name, problem))
            print("FAIL  %s" % problem)
        else:
            print("ok    (%ss, model %s, %d hook call)"
                  % (result["seconds"], result["model"] or "unreported",
                     result["hook_calls"]))

    verdict = {
        "append_reaches_model": not any(r["problem"] for r in results
                                        if r["case"] == "prompt-append"),
        "append_is_causal": not any(r["problem"] for r in results
                                    if r["case"] == "prompt-control"),
        "hook_fires_for_command": not any(r["problem"] for r in results
                                          if r["case"] == "command-append"),
        "once_per_admission": all(r["hook_calls"] == 1 for r in results),
    }
    evidence = {
        "probe": "P1",
        "question": "does an appended prompt reach the model, and does a command run the hook",
        "host": host,
        "ran_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "platform": sys.platform,
        "python": sys.version.split()[0],
        "conditions": {
            "server": "opencode --standalone (private server, not the shared service)",
            "cwd": "a throwaway project holding only .opencode/plugins/p1probe/index.js "
                   "and .opencode/commands/p1cmd.md",
            "model": "whatever the host resolves by default; recorded per case",
            "codeword": CODEWORD,
            "command": "/" + COMMAND_NAME,
        },
        "verdict": verdict,
        "cases": results,
    }
    if not os.path.isdir(EVIDENCE_DIR):
        os.makedirs(EVIDENCE_DIR)
    with open(EVIDENCE, "w") as handle:
        json.dump(evidence, handle, indent=2, sort_keys=True)
        handle.write("\n")

    print()
    print("verdict: append reaches model=%s, causal=%s, command runs hook=%s, once=%s"
          % (verdict["append_reaches_model"], verdict["append_is_causal"],
             verdict["hook_fires_for_command"], verdict["once_per_admission"]))
    print("evidence: %s" % os.path.relpath(EVIDENCE, ROOT))
    if failures:
        print("P1: FAILED")
        for item in failures:
            print("  %s" % item)
        return 1
    print("P1: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
