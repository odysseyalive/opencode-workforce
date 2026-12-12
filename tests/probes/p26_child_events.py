#!/usr/bin/env python3
"""P26: does a spawned child session have its own start/end events?

11.2. The source's `SubagentStart` / `SubagentStop` rows give the turn budget its transcript,
the widen half its own agent's work order, and the ledger the agent's own end. F28 measured
the child's id in the spawn result; no probe has measured whether the plugin sees that child's
lifecycle. This probe spawns one `explore` subagent and logs every event type and session id,
plus the spawn result, then reports what the child produced.

Writes `tests/probes/evidence/p26_child_events.json`. Exits 2 without opencode.
"""
import json, os, shutil, sys, tempfile, time
HERE = os.path.dirname(os.path.realpath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import p1_prompt as harness  # noqa: E402
EVIDENCE_DIR = os.path.join(ROOT, "tests", "probes", "evidence")
EVIDENCE = os.path.join(EVIDENCE_DIR, "p26_child_events.json")
PROMPT = ("Use the subagent tool once, with agent explore, to read README.md and report its "
          "first line. Then reply DONE with what it said.")
OBSERVER = (
    "    if (process.env.OWF_P26_LOG) {\n"
    "      fs.appendFileSync(process.env.OWF_P26_LOG, JSON.stringify({kind:\"start\"})+\"\\n\");\n"
    "      const controller = new AbortController();\n"
    "      void (async () => {\n"
    "        try {\n"
    "          for await (const event of ctx.event.subscribe({ signal: controller.signal })) {\n"
    "            try {\n"
    "              const data = event && event.data ? event.data : {};\n"
    "              fs.appendFileSync(process.env.OWF_P26_LOG, JSON.stringify({\n"
    "                kind: \"event\", type: event.type, sessionID: data.sessionID || data.id || null,\n"
    "                parentID: data.parentID || null, info: data.info ? { parentID:\n"
    "                  data.info.parentID || null, agent: data.info.agent || null } : null\n"
    "              }) + \"\\n\");\n"
    "            } catch (error) { /* one bad event */ }\n"
    "          }\n"
    "        } catch (error) { /* no stream */ }\n"
    "      })();\n"
    "      await ctx.tool.hook(\"execute.after\", (event) => {\n"
    "        try {\n"
    "          if (String(event.tool).toLowerCase() !== \"subagent\") return;\n"
    "          const r = event.result || {}; const m = r.metadata || {};\n"
    "          fs.appendFileSync(process.env.OWF_P26_LOG, JSON.stringify({kind: \"spawn\",\n"
    "            child: m.sessionID || (r.output && r.output.sessionID) || null,\n"
    "            status: event.status || null }) + \"\\n\");\n"
    "        } catch (error) { /* no spawn */ }\n"
    "      });\n"
    "    }\n")
def write(path, text):
    d=os.path.dirname(path)
    if d: os.makedirs(d, exist_ok=True)
    open(path,"w").write(text)
def main():
    host=harness.host_version()
    if not host:
        sys.stderr.write("P26: opencode is not on PATH\n"); return 2
    workdir=tempfile.mkdtemp(prefix="owf-p26-"); logdir=tempfile.mkdtemp(prefix="owf-p26-logs-")
    log=os.path.join(logdir,"events.jsonl"); server=None; problem=None; records=[]
    try:
        plugin=os.path.join(workdir,".opencode","plugins","owf")
        shutil.copytree(os.path.join(ROOT,"owf","plugin"),plugin)
        index=os.path.join(plugin,"index.js"); src=open(index).read()
        marker="async setup(ctx) {\n"
        if marker not in src: raise RuntimeError("p26: setup marker not found")
        write(index, src.replace(marker, marker+OBSERVER, 1))
        write(os.path.join(workdir,"README.md"),"# P26 child fixture\n")
        cfg=os.path.join(logdir,"config","opencode"); os.makedirs(cfg)
        for name in ("opencode.json","cli.json"):
            origin=os.path.join(os.path.expanduser("~"),".config","opencode",name)
            if os.path.isfile(origin): shutil.copy2(origin, os.path.join(cfg,name))
        env=dict(os.environ)
        env["OWF_TASK_KINDS"]=os.path.join(ROOT,"owf","data","task-kinds.json")
        env["OWF_GATE"]="off"; env["OWF_JURY"]="off"; env["OWF_P26_LOG"]=log
        env["XDG_CONFIG_HOME"]=os.path.join(logdir,"config")
        server,url,password,serve_log=harness.start_server(workdir,env)
        sid=harness.api(url,password,"post","/api/session",{})["data"]["id"]
        harness.api(url,password,"post","/api/session/%s/prompt"%sid,{"text":PROMPT})
        harness.api(url,password,"post","/api/experimental/session/%s/wait"%sid,{},timeout=240)
        time.sleep(1)
        try:
            for line in open(log):
                line=line.strip()
                if line: records.append(json.loads(line))
        except (IOError, ValueError): pass
    except Exception as exc:
        problem="run failed: %s"%exc
    finally:
        harness.stop_server(server)
        shutil.rmtree(workdir,ignore_errors=True); shutil.rmtree(logdir,ignore_errors=True)
    spawns=[r for r in records if r.get("kind")=="spawn"]
    child=(spawns[0].get("child") if spawns else None)
    events=[r for r in records if r.get("kind")=="event"]
    child_events=[e for e in events if child and (e.get("sessionID")==child or
                  (e.get("info") or {}).get("parentID")==child)]
    turn_ends=[e for e in child_events if e.get("type")=="session.execution.succeeded"]
    checks={
        "a_child_was_spawned": bool(child),
        "the_child_has_its_own_events": bool(child_events),
        "the_child_reached_a_turn_end": bool(turn_ends),
        "an_event_names_the_parent": any(e.get("parentID") for e in events),
    }
    payload={"probe":"P26 child session events","host":host,
             "measured_at":time.strftime("%Y-%m-%dT%H:%M:%S%z"),"prompt":PROMPT,
             "child":child,"spawns":spawns,"records":records[-400:],"checks":checks,
             "problem":problem}
    if not os.path.isdir(EVIDENCE_DIR): os.makedirs(EVIDENCE_DIR)
    with open(EVIDENCE,"w") as f: json.dump(payload,f,indent=2,sort_keys=True); f.write("\n")
    for name in sorted(checks): print("%-42s %s"%(name,"PASS" if checks[name] else "FAIL"))
    if problem: print("problem: %s"%problem)
    return 0 if not problem else 1
if __name__=="__main__":
    sys.exit(main())
