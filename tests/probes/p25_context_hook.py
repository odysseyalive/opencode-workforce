#!/usr/bin/env python3
"""P25: does a `context`-hook addition reach the model on a later request of the same turn?

F33 measured that an entry put mid-turn does not; F34 the same for a tool result. The docs say
`context` runs for the agent loop *including tool-driven continuations*, and its `event.system`
is mutable. If a part pushed there is seen by the model after a tool call, the port has a
mid-turn carrier for the guards and the display. The probe asks the model to report whether the
marker is in its instructions: model compliance is the measurement, one run.

Writes `tests/probes/evidence/p25_context_hook.json`. Exits 2 without opencode.
"""
import json, os, shutil, sys, tempfile, time
HERE = os.path.dirname(os.path.realpath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import p1_prompt as harness  # noqa: E402
EVIDENCE_DIR = os.path.join(ROOT, "tests", "probes", "evidence")
EVIDENCE = os.path.join(EVIDENCE_DIR, "p25_context_hook.json")
PROMPT = ("Run the shell tool to run exactly: echo hello. Then reply with P25 SEEN if your "
          "system instructions contain the text P25-MARK, otherwise reply P25 NOT.")
OBSERVER = (
    "    if (process.env.OWF_P25) {\n"
    "      let n = 0;\n"
    "      await ctx.session.hook(\"context\", (event) => {\n"
    "        try {\n"
    "          n += 1;\n"
    "          if (n < 2) return;\n"
    "          event.system.push({ type: \"text\", text: \"P25-MARK\" });\n"
    "        } catch (error) { /* the reply is the answer */ }\n"
    "      });\n"
    "    }\n")
def write(path, text):
    d = os.path.dirname(path)
    if d: os.makedirs(d, exist_ok=True)
    open(path, "w").write(text)
def main():
    host = harness.host_version()
    if not host:
        sys.stderr.write("P25: opencode is not on PATH\n"); return 2
    workdir = tempfile.mkdtemp(prefix="owf-p25-")
    logdir = tempfile.mkdtemp(prefix="owf-p25-logs-")
    server = None; problem = None; reply = ""
    try:
        plugin = os.path.join(workdir, ".opencode", "plugins", "owf")
        shutil.copytree(os.path.join(ROOT, "owf", "plugin"), plugin)
        index = os.path.join(plugin, "index.js")
        src = open(index).read()
        marker = "async setup(ctx) {\n"
        if marker not in src: raise RuntimeError("p25: setup marker not found")
        write(index, src.replace(marker, marker + OBSERVER, 1))
        write(os.path.join(workdir, "README.md"), "# P25 context fixture\n")
        cfg = os.path.join(logdir, "config", "opencode"); os.makedirs(cfg)
        for name in ("opencode.json", "cli.json"):
            origin = os.path.join(os.path.expanduser("~"), ".config", "opencode", name)
            if os.path.isfile(origin): shutil.copy2(origin, os.path.join(cfg, name))
        env = dict(os.environ)
        env["OWF_TASK_KINDS"] = os.path.join(ROOT, "owf", "data", "task-kinds.json")
        env["OWF_GATE"] = "off"; env["OWF_JURY"] = "off"; env["OWF_P25"] = "1"
        env["XDG_CONFIG_HOME"] = os.path.join(logdir, "config")
        server, url, password, serve_log = harness.start_server(workdir, env)
        sid = harness.api(url, password, "post", "/api/session", {})["data"]["id"]
        harness.api(url, password, "post", "/api/session/%s/prompt" % sid, {"text": PROMPT})
        harness.api(url, password, "post",
                    "/api/experimental/session/%s/wait" % sid, {}, timeout=180)
        time.sleep(1)
        messages = harness.api(url, password, "get", "/api/session/%s/message" % sid)
        reply = harness.assistant_text(messages)
        if not reply: problem = "no reply; log: %s" % serve_log
    except Exception as exc:
        problem = "run failed: %s" % exc
    finally:
        harness.stop_server(server)
        shutil.rmtree(workdir, ignore_errors=True); shutil.rmtree(logdir, ignore_errors=True)
    checks = {"the_model_saw_the_midturn_marker": "P25 SEEN" in reply.upper()}
    payload = {"probe": "P25 context hook mid-turn", "host": host,
               "measured_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
               "prompt": PROMPT, "reply": reply[-600:], "checks": checks, "problem": problem}
    if not os.path.isdir(EVIDENCE_DIR): os.makedirs(EVIDENCE_DIR)
    with open(EVIDENCE, "w") as f:
        json.dump(payload, f, indent=2, sort_keys=True); f.write("\n")
    for name in sorted(checks):
        print("%-42s %s" % (name, "PASS" if checks[name] else "FAIL"))
    if problem: print("problem: %s" % problem)
    return 0 if not problem else 1
if __name__ == "__main__":
    sys.exit(main())
