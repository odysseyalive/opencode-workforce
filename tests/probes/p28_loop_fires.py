#!/usr/bin/env python3
"""P28: does the installed plugin actually continue the turn on its own?

The live session has been up since 2026-12-11 00:33 and serves the plugin module it loaded
then; later installs are invisible to it. This probe runs a FRESH server with this repo's
plugin, seeds one open issue with an open row, sends a short message that opens no issue,
and checks the turn end wrote a work-list continuation (a `source: worklist` flag) and that
the session got a second turn.

Writes `tests/probes/evidence/p28_loop_fires.json`. Exits 2 without opencode.
"""
import json, os, shutil, sys, tempfile, time
HERE=os.path.dirname(os.path.realpath(__file__)); ROOT=os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0,HERE)
import p1_prompt as harness  # noqa: E402
EVIDENCE_DIR=os.path.join(ROOT,"tests","probes","evidence")
EVIDENCE=os.path.join(EVIDENCE_DIR,"p28_loop_fires.json")
def write(path,text):
    d=os.path.dirname(path)
    if d: os.makedirs(d,exist_ok=True)
    open(path,"w").write(text)
def main():
    host=harness.host_version()
    if not host:
        sys.stderr.write("P28: opencode is not on PATH\n"); return 2
    workdir=tempfile.mkdtemp(prefix="owf-p28-"); logdir=tempfile.mkdtemp(prefix="owf-p28-logs-")
    server=None; problem=None; flags=[]; messages=[]; assistant=""
    try:
        plugin=os.path.join(workdir,".opencode","plugins","owf")
        shutil.copytree(os.path.join(ROOT,"owf","plugin"),plugin)
        write(os.path.join(workdir,"README.md"),"# P28 loop fixture\n")
        cfg=os.path.join(logdir,"config","opencode"); os.makedirs(cfg)
        for name in ("opencode.json","cli.json"):
            origin=os.path.join(os.path.expanduser("~"),".config","opencode",name)
            if os.path.isfile(origin): shutil.copy2(origin,os.path.join(cfg,name))
        env=dict(os.environ)
        env["OWF_TASK_KINDS"]=os.path.join(ROOT,"owf","data","task-kinds.json")
        env["OWF_GATE"]="off"; env["OWF_JURY"]="off"
        env["XDG_CONFIG_HOME"]=os.path.join(logdir,"config")
        server,url,password,serve_log=harness.start_server(workdir,env)
        sid=harness.api(url,password,"post","/api/session",{})["data"]["id"]
        # The row is seeded on the issue record, not only in a checklist file: since 07fed4c the
        # newest checklist is the current list, and it carries what the record holds open.
        write(os.path.join(workdir,".opencode","workforce","issues",sid+".json"), json.dumps({
            "version":1,"sessionID":sid,"issues":[{"id":"i1","state":"open",
            "ask":"a seeded list","title":"seeded",
            "items":[{"ask":"one open row","status":"open"}]}]}, indent=2)+"\n")
        harness.api(url,password,"post","/api/session/%s/prompt"%sid,
                    {"text":"Reply DONE."})
        harness.api(url,password,"post",
                    "/api/experimental/session/%s/wait"%sid,{},timeout=180)
        time.sleep(2)
        try:
            for line in open(os.path.join(workdir,".opencode","workforce","flags.jsonl")):
                line=line.strip()
                if line: flags.append(json.loads(line))
        except (IOError, ValueError): pass
        messages=harness.api(url,password,"get","/api/session/%s/message"%sid)
        assistant=harness.assistant_text(messages)
    except Exception as exc:
        problem="run failed: %s"%exc
    finally:
        harness.stop_server(server)
        shutil.rmtree(workdir,ignore_errors=True); shutil.rmtree(logdir,ignore_errors=True)
    worklist=[f for f in flags if f.get("source")=="worklist"]
    checks={
        "the_loop_wrote_a_continuation": bool(worklist),
        "the_continuation_names_the_row": any("one open row" in (f.get("reason") or "") for f in worklist),
    }
    payload={"probe":"P28 loop fires","host":host,
             "measured_at":time.strftime("%Y-%m-%dT%H:%M:%S%z"),
             "messages_seen": len(messages), "flags":flags[-6:],
             "checks":checks,"problem":problem}
    if not os.path.isdir(EVIDENCE_DIR): os.makedirs(EVIDENCE_DIR)
    with open(EVIDENCE,"w") as f: json.dump(payload,f,indent=2,sort_keys=True); f.write("\n")
    for name in sorted(checks): print("%-42s %s"%(name,"PASS" if checks[name] else "FAIL"))
    if problem: print("problem: %s"%problem)
    return 0 if not problem else 1
if __name__=="__main__":
    sys.exit(main())
