#!/usr/bin/env python3
"""P27: does the F35 carrier reach a SPAWNED child session's later requests?

F35 measured a `context`-hook system part seen by the main session. The turn budget's notice
and the widen half need the same what-mid-run carrier inside a child. P26 measured the child's
own events and its readable transcript (F36). This probe pushes a marker on the child's second
request and asks the child to report whether it saw it.

Writes `tests/probes/evidence/p27_child_carrier.json`. Exits 2 without opencode.
"""
import json, os, shutil, sys, tempfile, time
HERE=os.path.dirname(os.path.realpath(__file__)); ROOT=os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0,HERE)
import p1_prompt as harness  # noqa: E402
EVIDENCE_DIR=os.path.join(ROOT,"tests","probes","evidence")
EVIDENCE=os.path.join(EVIDENCE_DIR,"p27_child_carrier.json")
PROMPT=("Use the subagent tool once with agent explore and this prompt: \"Run the shell tool "
        "to run exactly: echo hi. Then reply P27 SEEN if your system instructions contain "
        "P27-MARK, otherwise reply P27 NOT.\" Then report what it replied.")
OBSERVER=(
    "    if (process.env.OWF_P27) {\n"
    "      const counts = new Map();\n"
    "      let main = null;\n"
    "      const controller = new AbortController();\n"
    "      void (async () => {\n"
    "        try {\n"
    "          for await (const event of ctx.event.subscribe({ signal: controller.signal })) {\n"
    "            const data = event && event.data ? event.data : {};\n"
    "            if (event && event.type === \"session.created\") {\n"
    "              const id = data.id || data.sessionID;\n"
    "              const parent = (data.info && data.info.parentID) || data.parentID;\n"
    "              if (id && parent) children.add(id);\n"
    "            }\n"
    "          }\n"
    "        } catch (error) { /* no stream */ }\n"
    "      })();\n"
    "      await ctx.tool.hook(\"execute.after\", (event) => {\n"
    "        try {\n"
    "          if (String(event.tool).toLowerCase() !== \"subagent\") return;\n"
    "          const r = event.result || {}; const m = r.metadata || {};\n"
    "          const child = m.sessionID || (r.output && r.output.sessionID);\n"
    "          if (child && process.env.OWF_P27_CHILD) {\n"
    "            fs.writeFileSync(process.env.OWF_P27_CHILD, String(child));\n"
    "          }\n"
    "        } catch (error) { /* no spawn */ }\n"
    "      });\n"
    "      await ctx.session.hook(\"context\", (event) => {\n"
    "        try {\n"
    "          const n = (counts.get(event.sessionID) || 0) + 1;\n"
    "          counts.set(event.sessionID, n);\n"
    "          if (!main) { main = event.sessionID; return; }\n"
    "          if (event.sessionID === main || n < 2) return;\n"
    "          event.system.push({ type: \"text\", text: \"P27-MARK\" });\n"
    "        } catch (error) { /* the reply is the answer */ }\n"
    "      });\n"
    "    }\n")
def write(path,text):
    d=os.path.dirname(path)
    if d: os.makedirs(d,exist_ok=True)
    open(path,"w").write(text)
def main():
    host=harness.host_version()
    if not host:
        sys.stderr.write("P27: opencode is not on PATH\n"); return 2
    workdir=tempfile.mkdtemp(prefix="owf-p27-"); logdir=tempfile.mkdtemp(prefix="owf-p27-logs-")
    server=None; problem=None; reply=""
    try:
        plugin=os.path.join(workdir,".opencode","plugins","owf")
        shutil.copytree(os.path.join(ROOT,"owf","plugin"),plugin)
        index=os.path.join(plugin,"index.js"); src=open(index).read()
        marker="async setup(ctx) {\n"
        if marker not in src: raise RuntimeError("p27: setup marker not found")
        write(index,src.replace(marker,marker+OBSERVER,1))
        write(os.path.join(workdir,"README.md"),"# P27 child carrier fixture\n")
        cfg=os.path.join(logdir,"config","opencode"); os.makedirs(cfg)
        for name in ("opencode.json","cli.json"):
            origin=os.path.join(os.path.expanduser("~"),".config","opencode",name)
            if os.path.isfile(origin): shutil.copy2(origin,os.path.join(cfg,name))
        env=dict(os.environ)
        env["OWF_TASK_KINDS"]=os.path.join(ROOT,"owf","data","task-kinds.json")
        child_file=os.path.join(logdir,"child.txt")
        env["OWF_GATE"]="off"; env["OWF_JURY"]="off"; env["OWF_P27"]="1"
        env["OWF_P27_CHILD"]=child_file
        env["XDG_CONFIG_HOME"]=os.path.join(logdir,"config")
        server,url,password,serve_log=harness.start_server(workdir,env)
        sid=harness.api(url,password,"post","/api/session",{})["data"]["id"]
        harness.api(url,password,"post","/api/session/%s/prompt"%sid,{"text":PROMPT})
        harness.api(url,password,"post","/api/experimental/session/%s/wait"%sid,{},timeout=300)
        time.sleep(1)
        messages=harness.api(url,password,"get","/api/session/%s/message"%sid)
        reply=harness.assistant_text(messages)
        child=None
        try: child=open(child_file).read().strip() or None
        except (IOError, OSError): child=None
        if child:
            deadline=time.time()+180
            while time.time()<deadline:
                try:
                    cm=harness.api(url,password,"get","/api/session/%s/message"%child)
                    text=harness.assistant_text(cm)
                except Exception:
                    text=""
                if "P27 SEEN" in text.upper() or "P27 NOT" in text.upper():
                    reply=text; break
                time.sleep(2)
    except Exception as exc:
        problem="run failed: %s"%exc
    finally:
        harness.stop_server(server)
        shutil.rmtree(workdir,ignore_errors=True); shutil.rmtree(logdir,ignore_errors=True)
    checks={"the_child_saw_the_midrun_marker":"P27 SEEN" in reply.upper()}
    payload={"probe":"P27 child mid-run carrier","host":host,
             "measured_at":time.strftime("%Y-%m-%dT%H:%M:%S%z"),"prompt":PROMPT,
             "reply":reply[-800:],"checks":checks,"problem":problem}
    if not os.path.isdir(EVIDENCE_DIR): os.makedirs(EVIDENCE_DIR)
    with open(EVIDENCE,"w") as f: json.dump(payload,f,indent=2,sort_keys=True); f.write("\n")
    for name in sorted(checks): print("%-42s %s"%(name,"PASS" if checks[name] else "FAIL"))
    if problem: print("problem: %s"%problem)
    return 0 if not problem else 1
if __name__=="__main__":
    sys.exit(main())
