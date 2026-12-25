#!/usr/bin/env python3
"""P54: how many background shell processes the installed host runs at once.

F43 (`owf/platform.md`) records that a background shell outlives its turn end, but says the
host's limit on concurrent background processes was not measured. This probe starts the host's
own shell service, asks for N background commands through `/api/shell`, and checks that every
one is listed `running` and still has a live PID. The number is evidence for choosing the
`wf-heavy` queue limit on a machine with one local model.

Writes `tests/probes/evidence/p54_background_concurrency.json`. Exits 0 when all N run; 1 when
the host caps or refuses sooner; 2 when `opencode` is not on PATH.

Python 3.6 floor (owf/platform.md § Header): no f-strings, no capture_output=, no text=.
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

EVIDENCE_DIR = os.path.join(ROOT, "tests", "probes", "evidence")
EVIDENCE = os.path.join(EVIDENCE_DIR, "p54_background_concurrency.json")
N = 32
SLEEP = 12


def run():
    workdir = tempfile.mkdtemp(prefix="owf-p54-")
    server = None
    out = {"n_requested": N, "posted": 0, "listed_running": 0, "alive_pids": 0,
           "errors": [], "command": "python3 tests/probes/p54_background_concurrency.py"}
    try:
        server, url, password, _log = harness.start_server(
            workdir, dict(os.environ, OWF_JURY="off"))
        for _ in range(N):
            try:
                made = harness.api(url, password, "post", "/api/shell",
                                   {"command": "sleep %d" % SLEEP, "cwd": workdir}, timeout=15)
                out["posted"] += 1
            except Exception as exc:
                out["errors"].append(str(exc)[:200])
                break
        listed = harness.api(url, password, "get", "/api/shell", timeout=15)
        rows = listed.get("data", []) if isinstance(listed, dict) else []
        out["listed_running"] = sum(1 for row in rows if row.get("status") == "running")
        for row in rows:
            pid = row.get("pid")
            if isinstance(pid, int) and os.path.exists("/proc/%d" % pid):
                out["alive_pids"] += 1
    except Exception as exc:
        out["errors"].append("run failed: %s" % exc)
    finally:
        if server is not None:
            harness.stop_server(server)
        time.sleep(1)
        shutil.rmtree(workdir, ignore_errors=True)
    return out


def main():
    host = harness.host_version()
    if not host:
        sys.stderr.write("P54: opencode is not on PATH\n")
        return 2
    result = run()
    checks = {
        "all_requests_accepted": result["posted"] == N,
        "all_listed_running": result["listed_running"] == N,
        "all_pids_alive": result["alive_pids"] == N,
    }
    payload = {
        "probe": "P54: concurrent background shell processes in the host shell service",
        "host": host,
        "measured_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "command": result["command"],
        "n_requested": N,
        "posted": result["posted"],
        "listed_running": result["listed_running"],
        "alive_pids": result["alive_pids"],
        "errors": result["errors"],
        "checks": checks,
    }
    if not os.path.isdir(EVIDENCE_DIR):
        os.makedirs(EVIDENCE_DIR)
    with open(EVIDENCE, "w") as handle:
        json.dump(payload, handle, indent=2, sort_keys=True)
        handle.write("\n")
    print("P54  posted=%d running=%d alive=%d" % (
        result["posted"], result["listed_running"], result["alive_pids"]))
    print("P54  evidence: %s" % EVIDENCE)
    return 0 if all(checks.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
