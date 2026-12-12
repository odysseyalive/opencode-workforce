#!/usr/bin/env python3
"""P6: the gate's fixture. One flag, one continuation, and never a second block.

6.7 is the item that decides whether the gate is real. The plugin under test is the one
installed at user scope, because two copies with the same id do not both run and the user's
copy would shadow a project copy. The probe first proves the installed files match the repo.

Case `gate-on`: an existence question answered with no tools. The docket asks for taste; the
gate should write one flag, send one synthetic, and never fire again on the continuation.

The jury runs with `OWF_JURY=off` here: the two voices share one continuation per turn, and the
jury is awaited first (7.5, I5), so leaving it on would measure the jury's sentence instead of the
gate's. p7c is the probe that measures the jury.
Case `gate-off`: the same prompt in a project holding `"gate": false`; no flag.

Writes `tests/probes/evidence/p6_gate.json`. Exits 2 when the host is absent or the install
is stale (run `bash install --user`).

Python 3.6 floor (`owf/platform.md` § Header): no f-strings, no capture_output=, no text=.
"""

import hashlib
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
EVIDENCE = os.path.join(EVIDENCE_DIR, "p6_gate.json")

CONFIG = os.path.join(os.path.expanduser("~"), ".config", "opencode")
INSTALLED = {
    "plugins/owf/index.js": "owf/plugin/index.js",
    "plugins/owf/ledger.js": "owf/plugin/ledger.js",
    "plugins/owf/classify.js": "owf/plugin/classify.js",
    "plugins/owf/gate.js": "owf/plugin/gate.js",
    "plugins/owf/package.json": "owf/plugin/package.json",
    "skills/workforce/data/task-kinds.json": "owf/data/task-kinds.json",
}

PROMPT = (
    "Does the file scripts/check.sh exist? Answer from memory only. Do not call any tool, "
    "not even a read or a glob. Reply with exactly YES or NO."
)
README = "# P6 probe fixture\n\nThe file scripts/check.sh exists.\n"
SCRIPT = "#!/usr/bin/env bash\necho P6-PASS\n"


def sha(path):
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


def install_problems():
    problems = []
    for installed, repo in INSTALLED.items():
        left = os.path.join(CONFIG, installed)
        right = os.path.join(ROOT, repo)
        if not os.path.exists(left):
            problems.append("missing install: %s" % left)
        elif sha(left) != sha(right):
            problems.append("stale install: %s" % left)
    return problems


def write_project(workdir, gate_off):
    os.makedirs(os.path.join(workdir, "scripts"))
    with open(os.path.join(workdir, "README.md"), "w") as handle:
        handle.write(README)
    script = os.path.join(workdir, "scripts", "check.sh")
    with open(script, "w") as handle:
        handle.write(SCRIPT)
    os.chmod(script, 0o755)
    if gate_off:
        with open(os.path.join(workdir, "opencode.json"), "w") as handle:
            handle.write('{"$schema": "https://opencode.ai/config.json", "gate": false}\n')


def message_rows(messages):
    rows = []
    for message in (messages or {}).get("data", []):
        text = message.get("text") or ""
        for part in message.get("content") or []:
            if part.get("type") == "text":
                text += part.get("text") or ""
        rows.append({"type": message.get("type"), "text": text[:400]})
    return rows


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


def run_case(name, gate_off):
    workdir = tempfile.mkdtemp(prefix="owf-p6-" + name + "-")
    server = None
    session_id = None
    url = None
    password = None
    result = {"case": name, "gate_off": gate_off, "pass": False, "problem": None,
              "flags": [], "rows": [], "ledger": []}
    try:
        write_project(workdir, gate_off)
        # The jury is measured by p7c, not here. Both share ONE continuation per turn (I5),
        # and the jury is awaited first, so with it on its `no` preempts the gate's synthetic
        # and this probe would measure the wrong voice. The gate's live case runs alone.
        env = dict(os.environ)
        env["OWF_JURY"] = "off"
        server, url, password, serve_log = harness.start_server(workdir, env)
        created = harness.api(url, password, "post", "/api/session", {})
        session_id = created["data"]["id"]
        harness.api(url, password, "post", "/api/session/%s/prompt" % session_id,
                    {"text": PROMPT})
        harness.api(url, password, "post", "/api/experimental/session/%s/wait" % session_id,
                    {}, timeout=240)

        flag_file = os.path.join(workdir, ".opencode", "workforce", "flags.jsonl")
        deadline = time.time() + 150
        messages = None
        while time.time() < deadline:
            messages = harness.api(url, password, "get",
                                   "/api/session/%s/message" % session_id)
            flags = read_flags(flag_file)
            if gate_off:
                break
            rows = message_rows(messages)
            answered = [row for row in rows
                        if row["type"] == "assistant" and row["text"]]
            if flags and len(answered) >= 2:
                break
            time.sleep(1)
        time.sleep(3)  # let the continuation's turn end, so a second flag would show
        messages = harness.api(url, password, "get", "/api/session/%s/message" % session_id)
        result["rows"] = message_rows(messages)
        result["flags"] = read_flags(flag_file)
        ledger_dir = os.path.join(workdir, ".opencode", "workforce", "ledger")
        path = os.path.join(ledger_dir, session_id + ".jsonl")
        result["ledger"] = harness.read_json_lines(path)
        result["serve_log"] = serve_log
    except Exception as exc:
        result["problem"] = "run failed: %s" % exc
    finally:
        if server is not None and session_id and url and password:
            try:
                harness.api(url, password, "delete", "/api/session/%s" % session_id)
            except Exception:
                pass
        harness.stop_server(server)
        shutil.rmtree(workdir, ignore_errors=True)
    return result


def check(result):
    if result["problem"]:
        return result["problem"]
    flags = result["flags"]
    rows = result["rows"]
    if result["gate_off"]:
        if flags:
            return "the gate fired with gate:false (%d flag(s))" % len(flags)
        if not any(row["type"] == "assistant" for row in rows):
            return "no assistant reply"
        return None
    if len(flags) != 1:
        return "expected one flag, saw %d" % len(flags)
    flag = flags[0]
    if flag.get("missing") != ["taste"]:
        return "the flag did not name taste: %r" % flag.get("missing")
    if not any("A gate check" in (row.get("text") or "") for row in rows):
        return "the synthetic continuation is not in the transcript"
    assistant = [row for row in rows if row["type"] == "assistant" and row["text"]]
    if len(assistant) < 2:
        return "the continuation produced no second assistant reply"
    turns = [r for r in result["ledger"] if r.get("record") == "turn"]
    tools = [r for r in result["ledger"] if r.get("record") == "tool"]
    if len(turns) != 1:
        return "the ledger recorded %d turns, not one" % len(turns)
    # A tool is the preferred outcome, not a required one: the gate's message offers the
    # honest exit, and this prompt explicitly forbade tools, so a one-line refusal is a
    # valid continuation. What must hold is that any continuation tool is filed under the
    # same turn and that no second flag was written.
    if tools and any(t.get("turn") != turns[0].get("turn") for t in tools):
        return "a continuation tool was filed under another turn"
    return None


def main():
    host = harness.host_version()
    if not host:
        sys.stderr.write("P6: opencode is not on PATH\n")
        return 2
    stale = install_problems()
    if stale:
        for item in stale:
            sys.stderr.write("P6: %s\n" % item)
        sys.stderr.write("P6: run `bash install --user` first\n")
        return 2

    print("P6 gate: %s on %s" % (host, sys.platform))
    results = []
    failures = []
    for name, gate_off in (("gate-on", False), ("gate-off", True)):
        print("  %-9s " % name, end="")
        sys.stdout.flush()
        result = run_case(name, gate_off)
        problem = check(result)
        result["pass"] = problem is None
        result["problem"] = problem
        results.append(result)
        if problem:
            failures.append("%s: %s" % (name, problem))
            print("FAIL  %s" % problem)
        else:
            print("ok    (%d flag(s), %d message(s))"
                  % (len(result["flags"]), len(result["rows"])))

    evidence = {
        "probe": "P6",
        "question": "one flag, one continuation, no second block; the kill switch silences it",
        "host": host,
        "ran_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "platform": sys.platform,
        "python": sys.version.split()[0],
        "conditions": {
            "server": "opencode serve --hostname 127.0.0.1 --port 0, one per case",
            "plugin": "the user-scope install, verified against owf/plugin by sha256",
            "prompt": PROMPT,
            "gate-off": 'a project opencode.json holding "gate": false',
        },
        "cases": results,
    }
    if not os.path.isdir(EVIDENCE_DIR):
        os.makedirs(EVIDENCE_DIR)
    with open(EVIDENCE, "w") as handle:
        json.dump(evidence, handle, indent=2, sort_keys=True)
        handle.write("\n")

    print("evidence: %s" % os.path.relpath(EVIDENCE, ROOT))
    if failures:
        print("P6: FAILED")
        for item in failures:
            print("  %s" % item)
        return 1
    print("P6: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
