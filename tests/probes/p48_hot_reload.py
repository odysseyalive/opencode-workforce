#!/usr/bin/env python3
"""P48: does a running server pick up a changed plugin, or does an install need a restart?

F38 was an observation from v2.4.6: a live session kept running the code it had started with. A
restart interrupts every session on the server, so a needless one is a cost. This probe rewrites
a loaded plugin on disk, first the entry file and then only a file it imports, and reads which
version the next prompt ran.

Writes `tests/probes/evidence/p48_hot_reload.json`. Exits 2 without opencode on PATH.
Python 3.6 floor (`owf/platform.md` § Header): no f-strings, no capture_output=, no text=.
"""

import json
import os
import shutil
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)

import p1_prompt as harness  # noqa: E402

EVIDENCE = os.path.join(HERE, "evidence", "p48_hot_reload.json")
ENTRY = """import fs from "node:fs";
import { HELPER } from "./helper.js";
const ENTRY = %s;
export default {
  id: "owf.p48probe",
  async setup(ctx) {
    await ctx.session.hook("prompt", () => {
      fs.appendFileSync(process.env.OWF_P48_LOG, ENTRY + "/" + HELPER + "\\n");
    });
  },
};
"""


def write(path, text):
    with open(path, "w") as handle:
        handle.write(text)


def main():
    host = harness.host_version()
    if not host:
        print("SKIP: opencode is not on PATH")
        return 2
    base = tempfile.mkdtemp(prefix="owf-p48-")
    plugin = os.path.join(base, ".opencode", "plugins", "p48")
    log = os.path.join(base, "versions.log")
    server = None
    os.makedirs(plugin)
    write(os.path.join(plugin, "index.js"), ENTRY % 1)
    write(os.path.join(plugin, "helper.js"), "export const HELPER = 1;\n")
    try:
        server, url, password, _ = harness.start_server(base, dict(os.environ, OWF_P48_LOG=log))
        session = harness.api(url, password, "post", "/api/session", {})["data"]["id"]

        def ask():
            harness.api(url, password, "post", "/api/session/%s/prompt" % session,
                        {"text": "Reply DONE."})
            time.sleep(1)

        ask()
        write(os.path.join(plugin, "index.js"), ENTRY % 2)
        time.sleep(5)
        ask()
        write(os.path.join(plugin, "helper.js"), "export const HELPER = 2;\n")
        time.sleep(5)
        ask()
    finally:
        harness.stop_server(server)
        seen = open(log).read().split() if os.path.exists(log) else []
        shutil.rmtree(base, ignore_errors=True)
    checks = {"the_entry_file_was_reloaded": seen[1:2] == ["2/1"],
              "an_imported_file_was_reloaded": seen[2:3] == ["2/2"]}
    write(EVIDENCE, json.dumps({"probe": "P48", "host": host, "checks": checks, "versions": seen,
                                "ran_at": time.strftime("%Y-%m-%dT%H:%M:%S%z")},
                               indent=1, sort_keys=True) + "\n")
    for name in sorted(checks):
        print("%-34s %s" % (name, "PASS" if checks[name] else "FAIL"))
    return 0 if all(checks.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
