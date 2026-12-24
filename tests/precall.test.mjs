// precall: the calls refused before they run, driven through the plugin's own hook, because the
// rules are worth nothing if the hook that carries them is not registered. The defect: a main
// session waited 15 minutes in the foreground while the user's next two messages sat queued.

import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";

import { askHeavy, heavyHint, namesElsewhere, refuse, shellChangesFiles }
  from "../owf/plugin/precall.js";
import { dispatchLine } from "../owf/plugin/dispatch.js";

const HERE = path.dirname(new URL(import.meta.url).pathname);
const made = [];
function temp(prefix) {
  made.push(fs.mkdtempSync(path.join(os.tmpdir(), prefix)));
  return made[made.length - 1];
}
process.on("exit", () => made.forEach((dir) => fs.rmSync(dir, { recursive: true, force: true })));
const PROJECT = temp("owf-precall-");
const base = (extra) => Object.assign({ project: PROJECT, roles: [],
                                        turn: { spawned: false, told: false } }, extra);

test("a foreground wait past the host default is refused; background and short ones pass", () => {
  assert.match(refuse("shell", { command: "x", timeout: 600000 }, base()), /600 s/);
  assert.equal(refuse("shell", { command: "x", timeout: 600000, background: true }, base()), "");
  assert.equal(refuse("shell", { command: "x", timeout: 120000 }, base()), "");
  assert.equal(refuse("shell", { command: "x" }, base()), "");
});

test("the first project edit is stopped once, only with an org and only with nobody spawned", () => {
  const org = base({ roles: ["engineering"] });
  assert.match(refuse("edit", { path: "a.js" }, org), /engineering/);
  assert.equal(refuse("edit", { path: "a.js" }, org), "");
  assert.equal(refuse("edit", { path: "a.js" }, base()), "");
  const spawned = base({ roles: ["engineering"], turn: { spawned: true, told: false } });
  assert.equal(refuse("write", { path: "a.js" }, spawned), "");
});

test("a file outside the project, or a work order, is never stopped", () => {
  for (const file of ["/etc/hosts", "../sibling/a.js", ".opencode/workforce/work/ORDER.md"]) {
    assert.equal(refuse("write", { path: file }, base({ roles: ["x"] })), "", file);
  }
});

test("an edit made through the shell is seen, and a command that only reads is not", () => {
  for (const command of ["sed -i s/a/b/ x.js", "cat > x.js <<'E'\nhi\nE",
                         "python3 - <<'E'\nopen('x','w').write('a')\nE",
                         "python3 -c \"open('x','w').write('a')\""]) {
    assert.equal(shellChangesFiles(command), true, command);
  }
  for (const command of ["sed -n 1p x.js", "perl -MList::Util -e 1", "git status 2>/dev/null",
                         "python3 - <<'E'\nimport sys; sys.stdout.write('a')\nE", "grep -i a x"]) {
    assert.equal(shellChangesFiles(command), false, command);
  }
});

test("a shell edit that names another place is not read as a project edit", () => {
  assert.equal(namesElsewhere("sed -i s/a/b/ ~/.config/x", null, PROJECT), true);
  assert.equal(namesElsewhere("sed -i s/a/b/ ../y/x", null, PROJECT), true);
  assert.equal(namesElsewhere("sed -i s/a/b/ src/x", null, PROJECT), false);
  assert.equal(namesElsewhere("sed -i s/a/b/ x", "/tmp", PROJECT), true);
});

test("the heavy words come from the script itself", () => {
  const hint = heavyHint(path.join(HERE, "..", "owf", "bin", "wf-heavy"));
  assert.ok(hint, "PREFILTER was not readable");
  for (const command of ["npm test", "npx playwright test", "cargo build", "bash run.sh"]) {
    assert.ok(hint.test(command), command);
  }
  for (const command of ["ls -la", "git log -1", "cat notes.md"]) {
    assert.ok(!hint.test(command), command);
  }
});

test("a gate that cannot run lets the call run", async () => {
  assert.deepEqual(await askHeavy("/nonexistent/wf-heavy", "--gate", {}), {});
});

test("the dispatch line names only the generic agents that are installed", () => {
  const line = dispatchLine(null, ["workforce-coder", "workforce-advisor"]);
  assert.match(line, /workforce-coder/);
  assert.match(line, /ask `workforce-advisor`/);
  assert.doesNotMatch(line, /workforce-writer/);
  assert.doesNotMatch(dispatchLine(null, []), /workforce-/);
});

// ---- the wiring ----
process.env.OWF_JURY = "off";
process.env.OWF_BIN = path.join(PROJECT, "no-owf");
process.env.OWF_HEAVY_BIN = path.join(PROJECT, "stub-heavy");
fs.writeFileSync(process.env.OWF_HEAVY_BIN, [
  'PREFILTER = re.compile(r"\\bheavyjob\\b", re.I)'.replace(/^/, "import re\n"),
  "import json, sys",
  "call = json.load(sys.stdin)",
  'if sys.argv[1] == "--release": print(json.dumps({"note": "NOTE-FROM-QUEUE"}))',
  'else: print(json.dumps({"deny": "QUEUED for " + (call["agent_id"] or "main")}))', "",
].join("\n"));

async function boot(sessions, agents) {
  const dir = temp("owf-wire-");
  const hooks = {};
  const add = (kind) => (name, fn) => { hooks[kind + "." + name] = fn; };
  const events = [];
  let wake = null;
  const sent = [];
  const ctx = {
    location: { directory: dir }, storage: { get: async () => null, set: async () => {} },
    shell: { hook: add("shell") }, permission: { hook: add("permission") },
    tool: { hook: add("tool") }, skill: { list: async () => [] },
    agent: { list: async () => ({ data: agents || [] }) },
    session: {
      hook: add("session"), context: async () => [],
      get: async ({ sessionID }) => Object.assign({ id: sessionID }, sessions[sessionID]),
      synthetic: async (arg) => { sent.push(arg); },
      instructions: { entry: { put: async () => {} } },
    },
    event: { subscribe: async function* ({ signal }) {
      while (!signal.aborted) {
        if (events.length) { yield events.shift(); continue; }
        await new Promise((done) => {
          wake = done;
          signal.addEventListener("abort", done, { once: true });
        });
      }
    } },
  };
  const mod = await import("../owf/plugin/index.js");
  const stop = await mod.default.setup(ctx);
  const call = (sessionID, tool, input, id) => hooks["tool.execute.before"](
    { sessionID, tool, input, id: id || "c1", agent: "build" });
  const request = async (sessionID, agent) => {
    const event = { sessionID, agent, messages: [{ role: "tool", content: [
      { type: "tool-result", result: { type: "text", value: "out" } }] }] };
    await hooks["session.context"](event);
    return event.messages[0].content[0].result.value;
  };
  const push = async (type, sessionID) => {
    events.push({ type: "session.execution." + type, data: { sessionID } });
    if (wake) wake();
    await new Promise((done) => setTimeout(done, 700));
  };
  return { dir, hooks, call, request, push, stop, sent };
}

test("the hook refuses the main session's long wait and leaves a subagent's alone", async () => {
  const h = await boot({ ses_main: {}, ses_kid: { parentID: "ses_main" } });
  const long = { command: "sleep 1", timeout: 500000 };
  await assert.rejects(h.call("ses_main", "shell", long), /500 s/);
  await h.call("ses_kid", "shell", long);
  h.stop();
});

test("the hook asks the queue for a heavy command, says who is asking, and hands over notices",
  async () => {
    const h = await boot({ ses_main: {}, ses_kid: { parentID: "ses_main" } });
    await assert.rejects(h.call("ses_main", "shell", { command: "heavyjob" }), /QUEUED for main/);
    await assert.rejects(h.call("ses_kid", "shell", { command: "heavyjob" }), /QUEUED for ses_kid/);
    await h.call("ses_main", "shell", { command: "ls" });
    await h.hooks["tool.execute.after"]({ sessionID: "ses_main", tool: "shell", id: "c2",
      input: { command: "ls" }, status: "completed", result: { metadata: {} } });
    assert.match(await h.request("ses_main", "build"), /NOTE-FROM-QUEUE/);
    h.stop();
  });

test("a capped child is warned in its own requests, marked cut, and resumed", async () => {
  const h = await boot({ ses_main: {}, ses_kid: { parentID: "ses_main" } },
                       [{ id: "coder", steps: 5 }]);
  await h.hooks["session.prompt"]({ sessionID: "ses_main",
    prompt: { text: "Please port the passages module from the source into this project, all of it." } });
  await h.call("ses_main", "subagent", { agent: "coder", prompt: "x" });
  await h.hooks["tool.execute.after"]({ sessionID: "ses_main", tool: "subagent", id: "c1",
    input: { agent: "coder", description: "port", prompt: "x" }, status: "completed",
    result: { metadata: { sessionID: "ses_kid", status: "running" } } });
  const heard = [];
  for (let step = 0; step < 5; step += 1) heard.push(await h.request("ses_kid", "coder"));
  assert.deepEqual(heard.map((text) => /RETURN NOW/.test(text)), [false, false, true, false, false]);
  await h.push("succeeded", "ses_kid");
  assert.match(await h.request("ses_main", "build"), /used all 5 of its steps/);
  await assert.rejects(h.call("ses_main", "subagent", { agent: "coder", prompt: "x" }), /ses_kid/);
  await h.call("ses_main", "subagent", { agent: "coder", prompt: "x", sessionID: "ses_kid" });
  h.stop();
});
