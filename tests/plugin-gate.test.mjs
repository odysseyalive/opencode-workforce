// plugin-gate: the turn-end order must survive a continuation.
//
// The defect this file exists to prevent, named by the handoff of 2026-12-12: the branch
// that consumes a gate or jury continuation returned true without sending anything, so
// `turnEnd` treated that stage as fired and never reached the work list; the plan turn that
// follows a gate block was never worked. And the once-per-turn key was
// `gate.fired.<session>.<turn>`, while `state.turn` advances only on a real prompt; a
// synthetic continuation does not reach the prompt hook (F39), so every continuation of one
// user message shared one key: after the first block, `blockedBefore` was true and the gate
// and the ASKS line were skipped for every later plan.
//
// The unit tests in `gate.test.mjs` prove `decide` from values. They cannot fail when the
// wiring that calls it is removed, so this file drives `owf/plugin/index.js` through the real
// turn-end event with a fake host: the gate fires, its continuation is consumed, the work
// list runs, and the next plan is judged under a new key.
//
// The third defect, measured live on 2026-12-12: `gateTurnEnded` answered true when `live`
// held nothing for the session, and `turnEnd` reads true as "this stage sent a continuation".
// The map is memory, so after a server restart the first turn end reached no voice at all and
// the loop stopped until the user wrote again. A turn with no live state is now answered false
// by the gate and the work list rebuilds its own state; that is the third test.

import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";

const HERE = path.dirname(new URL(import.meta.url).pathname);
const ENTRY = path.resolve(HERE, "..", "owf", "plugin", "index.js");

// Read by `index.js` at import time. The gate stays on; the jury would spawn a real session,
// and the dispatcher would spawn a child, so both are off. The ledger, issues and work list
// are the surfaces this file needs.
process.env.OWF_JURY = "off";
process.env.OWF_DISPATCH = "off";
process.env.OWF_TZ = "off";
process.env.OWF_BIN = path.join(os.tmpdir(), "owf-does-not-exist");
delete process.env.OWF_GATE;

const SESSION = "ses_gate0001";

function sleep(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

// A fake host: the hook points `index.js` registers, an instruction store, a storage map, a
// record of every synthetic continuation, and an event bus the test pushes
// `session.execution.succeeded` onto (F9 measured that event name).
function host(options) {
  const opts = options || {};
  const sessionID = opts.session || SESSION;
  const info = opts.info || { id: sessionID, agent: "build" };
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "owf-gate-"));
  fs.mkdirSync(path.join(dir, ".opencode"), { recursive: true });
  const hooks = { prompt: [], tool: [], context: [], perm: [], shell: [] };
  const entries = {};
  const storage = new Map();
  const synthetic = [];
  const bus = { queue: [], wake: null, closed: false };
  let reply = "The row is planned.";

  const ctx = {
    location: { directory: dir },
    storage: {
      get: async (key) => storage.get(key),
      set: async (key, value) => { storage.set(key, value); },
    },
    shell: { hook: (name, fn) => hooks.shell.push([name, fn]) },
    permission: { hook: (name, fn) => hooks.perm.push([name, fn]) },
    tool: { hook: (name, fn) => hooks.tool.push([name, fn]) },
    skill: { list: async () => [] },
    session: {
      hook: (name, fn) => hooks[name].push(fn),
      get: async () => info,
      context: async () => [{ type: "assistant", content: [{ type: "text", text: reply }] }],
      synthetic: async (arg) => { synthetic.push(arg); },
      instructions: {
        entry: {
          put: async (arg) => { entries[arg.key] = arg.value; },
        },
      },
    },
    event: {
      subscribe: async function* (options) {
        const signal = options && options.signal;
        while (!bus.closed) {
          if (!bus.queue.length) {
            await new Promise((resolve) => {
              bus.wake = resolve;
              if (signal) signal.addEventListener("abort", resolve, { once: true });
            });
            continue;
          }
          yield bus.queue.shift();
        }
      },
    },
  };
  return {
    dir, hooks, entries, storage, synthetic, bus, ctx, sessionID,
    setReply: (text) => { reply = text; },
    dispose: null,
  };
}

async function boot(options) {
  const h = host(options);
  const mod = await import(ENTRY);
  h.dispose = await mod.default.setup(h.ctx);
  return h;
}

async function prompt(h, text) {
  for (const fn of h.hooks.prompt) {
    await fn({ sessionID: h.sessionID, prompt: { text } });
  }
}

function asksFile(h) {
  const line = String(h.entries["owf.asks"] || "");
  const match = /asks checklist[^:]*: (\S+\.json)/i.exec(line);
  return match ? match[1] : null;
}

function checklist(issue, items) {
  return JSON.stringify({
    version: 1, issue: issue, prompt: "the ask", title: "the work",
    items: items, carried: [],
  }, null, 2);
}

// The open row the work list continues on. Written where the plugin reads it at a turn end,
// rather than through the tool hook, because this file is about the turn end.
function writeRow(h, file, ask) {
  fs.writeFileSync(file, checklist("i1", [{ ask: ask, status: "open" }]));
}

// A checklist whose only open work is carried from an earlier issue: the shape the loop
// stopped on with 13 visible rows and nothing of its own left.
function writeCarried(h, file, ask) {
  fs.writeFileSync(file, JSON.stringify({
    version: 1, issue: "i1", prompt: "", title: "",
    items: [],
    carried: [{ issue: "i9", ask: ask, status: "open", session: "ses_other" }],
  }, null, 2));
}

// A hook call is asynchronous and the turn end is an event on a subscription, so the
// assertion waits for the records rather than for a fixed number of milliseconds.
async function waitFor(read, what) {
  for (let tries = 0; tries < 400; tries += 1) {
    const value = read();
    if (value) return value;
    await sleep(10);
  }
  assert.fail("timed out waiting for " + what);
}

async function endTurn(h, count) {
  h.bus.queue.push({ type: "session.execution.succeeded", data: { sessionID: h.sessionID } });
  if (h.bus.wake) { const wake = h.bus.wake; h.bus.wake = null; wake(); }
  await waitFor(() => h.synthetic.length >= count, "synthetic #" + count);
}

const HISTORY = "Why was the passages module removed from this project after the port landed?";
const TWO_ASKS = "Two things: why was the passages module removed from this project, and " +
  "what happened to its tests?";
const WORK = "Please port the passages module from the source into this project now.";

test("the work list runs after a gate continuation, and the plan turn is judged again", async () => {
  const h = await boot();
  try {
    await prompt(h, HISTORY);
    const file = asksFile(h);
    assert.ok(file, "the prompt names the checklist file");
    writeRow(h, file, "port the passages module");

    await endTurn(h, 1);
    assert.equal(h.synthetic[0].description, "owf gate: hearing",
                 "the gate blocked on the untouched channel");

    // The turn this continuation starts is not judged by either voice (I5), but it must
    // reach the work list: that is the defect this test exists for.
    h.setReply("The row is planned.");
    await endTurn(h, 2);
    assert.equal(h.synthetic[1].description, "owf gate: worklist",
                 "the work list still runs after the gate's continuation");
    assert.match(h.synthetic[1].text, /PLAN THIS ASK/);

    // The plan turn ends. The gate must judge it, even though the previous turn was a
    // continuation of the same user message: the guard advanced with the continuation.
    await endTurn(h, 3);
    assert.equal(h.synthetic[2].description, "owf gate: hearing",
                 "the plan turn is gated under a new key");
    assert.ok(h.storage.has("gate.fired." + SESSION + ".1.0"),
              "the first block used the first cycle");
    assert.ok(h.storage.has("gate.fired." + SESSION + ".1.1"),
              "the plan turn used the next cycle, not the first block's key");
  } finally {
    h.dispose();
  }
});

// THE SOURCE'S `SubagentStop` RUNS THE GATE ON THE CHILD'S OWN ASK AND REPLY
// (`wf-widen:1329-1340`, 3055-3085). The port skipped every child at this voice, so a
// child's unopened channel was never named. The child's one continuation returns to it;
// the jury and the work list still skip it (the jury's flag is main-`Stop` only).
test("a child's own turn end runs the gate on the child's ask", async () => {
  const h = await boot({
    session: "ses_child0001",
    info: { id: "ses_child0001", agent: "explore", parentID: "ses_parent0001" },
  });
  try {
    await prompt(h, HISTORY);
    const file = asksFile(h);
    assert.ok(file, "the child prompt names its checklist file");
    writeRow(h, file, "port the passages module");
    await endTurn(h, 1);
    assert.equal(h.synthetic[0].description, "owf gate: hearing",
                 "the child is judged on its own ask");
  } finally {
    h.dispose();
  }
});

test("the ASKS line is checked once per user message, not once per plan turn", async () => {
  const h = await boot();
  try {
    await prompt(h, TWO_ASKS);
    const file = asksFile(h);
    writeRow(h, file, "port the passages module");
    h.setReply("The row is planned.");

    await endTurn(h, 1);
    assert.equal(h.synthetic[0].description, "owf gate: asks",
                 "the reply carries fewer sections than the message raised");
    assert.ok(h.storage.has("asks.checked." + SESSION + ".1"),
              "the first look is marked against the user's message");

    await endTurn(h, 2);
    assert.equal(h.synthetic[1].description, "owf gate: worklist");

    await endTurn(h, 3);
    assert.equal(h.synthetic[2].description, "owf gate: hearing",
                 "the plan turn is judged by the gate, not re-checked by the ASKS line");
    const asksKeys = [...h.storage.keys()].filter((key) => key.startsWith("asks.checked."));
    assert.deepEqual(asksKeys, ["asks.checked." + SESSION + ".1"],
                     "one ask check for the one message");
  } finally {
    h.dispose();
  }
});

test("the work list runs at a turn end with no live state, as after a restart", async () => {
  const h = await boot();
  try {
    // NO prompt hook: `live` stays empty, which is what a server restart leaves behind (the
    // map is memory, the ledger is a file). The checklist file is written straight into the
    // directory the plugin scans, because the prompt hook is what normally writes it.
    const dir = path.join(h.dir, ".opencode", "workforce", "asks");
    fs.mkdirSync(dir, { recursive: true });
    writeRow(h, path.join(dir, SESSION + ".i1.json"), "port the passages module");

    await endTurn(h, 1);
    assert.equal(h.synthetic[0].description, "owf gate: worklist",
                 "a turn with no live state still reaches the work list");
    assert.match(h.synthetic[0].text, /PLAN THIS ASK/,
                 "the row is planned, because no plan was ever sent for it");

    // A plan that names the ask and says what it will do passes the pre-work gate.
    h.setReply("Plan: port the passages module by reading the source and writing the port.");

    // The rebuilt state is installed, so the next end works the row it just planned instead
    // of planning it again, and the gate does not read the empty state as a continuation.
    await endTurn(h, 2);
    assert.equal(h.synthetic[1].description, "owf gate: worklist");
    assert.match(h.synthetic[1].text, /Do it now/,
                 "the second end works the planned row, so the plan/work cycle survives");
  } finally {
    h.dispose();
  }
});

test("the plan turn is gated on the ask, and a bad plan is re-planned", async () => {
  const h = await boot();
  try {
    await prompt(h, WORK);
    assert.match(String(h.entries["owf.gateline"] || ""), /Gate: clean/,
                 "the prompt publishes the gate's status line for the reply");
    const file = asksFile(h);
    writeRow(h, file, "port the passages module");

    h.setReply("The ask is planned.");
    await endTurn(h, 1);
    assert.equal(h.synthetic[0].description, "owf gate: worklist");
    assert.match(h.synthetic[0].text, /PLAN THIS ASK/);

    h.setReply("Done, moving on.");
    await endTurn(h, 2);
    assert.equal(h.synthetic[1].description, "owf gate: plan",
                 "a plan that does not name the ask is one continuation");

    h.setReply("Plan: port the passages module by reading its source and writing the port.");
    await endTurn(h, 3);
    assert.equal(h.synthetic[2].description, "owf gate: worklist",
                 "a failed plan sends a plan again, not the work");
    assert.match(h.synthetic[2].text, /PLAN THIS ASK/);

    await endTurn(h, 4);
    assert.equal(h.synthetic[3].description, "owf gate: worklist");
    assert.match(h.synthetic[3].text, /The ask you planned is: port the passages module/,
                 "the good plan is followed by the work");
  } finally {
    h.dispose();
  }
});

test("the work list continues on an open carried row when the session has no items", async () => {
  const h = await boot();
  try {
    await prompt(h, WORK);
    writeCarried(h, asksFile(h), "port the passages module from an earlier session");
    await endTurn(h, 1);
    assert.equal(h.synthetic[0].description, "owf gate: worklist");
    assert.match(h.synthetic[0].text, /port the passages module from an earlier session/);
  } finally {
    h.dispose();
  }
});

test("a carried row closed in the newest checklist is not reworked from an older copy", async () => {
  const h = await boot();
  try {
    await prompt(h, WORK);
    const dir = path.join(h.dir, ".opencode", "workforce", "asks");
    const older = path.join(dir, SESSION + ".i1.json");
    const newer = path.join(dir, SESSION + ".i2.json");
    const row = (status) => JSON.stringify({
      version: 1, issue: "i1", items: [],
      carried: [{ issue: "i9", ask: "port the passages module", status: status,
                  session: "ses_other" }],
    }, null, 2);
    fs.writeFileSync(older, row("open"));
    fs.writeFileSync(newer, row("done"));
    const now = Date.now() / 1000;
    fs.utimesSync(older, now - 10, now - 10);
    fs.utimesSync(newer, now, now);

    h.bus.queue.push({ type: "session.execution.succeeded", data: { sessionID: SESSION } });
    if (h.bus.wake) { const wake = h.bus.wake; h.bus.wake = null; wake(); }
    await sleep(150);
    assert.equal(h.synthetic.length, 0,
                 "the newest checklist's done status wins over the older open copy");
  } finally {
    h.dispose();
  }
});

test("a carried row whose home issue is closed is not work", async () => {
  const h = await boot();
  try {
    await prompt(h, WORK);
    const issuesDir = path.join(h.dir, ".opencode", "workforce", "issues");
    fs.mkdirSync(issuesDir, { recursive: true });
    fs.writeFileSync(path.join(issuesDir, "ses_other.json"),
      JSON.stringify({ version: 1, issues: [{ id: "i9", state: "closed", items: [] }] }));
    writeCarried(h, path.join(h.dir, ".opencode", "workforce", "asks",
                              SESSION + ".i1.json"), "port the passages module");

    h.bus.queue.push({ type: "session.execution.succeeded", data: { sessionID: SESSION } });
    if (h.bus.wake) { const wake = h.bus.wake; h.bus.wake = null; wake(); }
    await sleep(150);
    assert.equal(h.synthetic.length, 0,
                 "a closed home issue cannot be re-opened by its carried copy");
  } finally {
    h.dispose();
  }
});

test("an older checklist's open row is history, not current work", async () => {
  const h = await boot();
  try {
    await prompt(h, WORK);
    const dir = path.join(h.dir, ".opencode", "workforce", "asks");
    const older = path.join(dir, SESSION + ".i1.json");
    const newest = path.join(dir, SESSION + ".i2.json");
    writeCarried(h, older, "port the passages module");
    fs.writeFileSync(newest, JSON.stringify({
      version: 1, issue: "i2", items: [], carried: [],
    }, null, 2));
    const now = Date.now() / 1000;
    fs.utimesSync(older, now - 10, now - 10);
    fs.utimesSync(newest, now, now);

    h.bus.queue.push({ type: "session.execution.succeeded", data: { sessionID: SESSION } });
    if (h.bus.wake) { const wake = h.bus.wake; h.bus.wake = null; wake(); }
    await sleep(150);
    assert.equal(h.synthetic.length, 0,
                 "the newest checklist is empty, so the older open copy is not work");
  } finally {
    h.dispose();
  }
});

// Measured 2026-12-21 on v2.6.6: from 8f49326 on, `refreshIndex` threw as soon as the index
// held a second session, which ended the prompt hook before the turn was recorded. Every case
// above boots one session, so all of them stayed green while the plugin was dead.
test("a second session in the index does not stop the prompt from being recorded", async () => {
  const h = await boot();
  try {
    const dir = path.join(h.dir, ".opencode", "workforce", "issues");
    fs.mkdirSync(dir, { recursive: true });
    fs.writeFileSync(path.join(dir, "ses_other.json"),
      JSON.stringify({ version: 1, issues: [{ id: "i1", state: "open", items: [] }] }));
    fs.writeFileSync(path.join(dir, "index.json"), JSON.stringify({
      version: 1, updated: "2020-01-01T00:00:00.000Z",
      sessions: { ses_other: { updated: "2020-01-01T00:00:00.000Z",
                               file: "ses_other.json", open: [] } },
    }));
    await prompt(h, WORK);
    const ledger = fs.readFileSync(
      path.join(h.dir, ".opencode", "workforce", "ledger", SESSION + ".jsonl"), "utf8");
    assert.match(ledger, /"source":"prompt"/);
    const index = JSON.parse(fs.readFileSync(path.join(dir, "index.json"), "utf8"));
    assert.notEqual(index.sessions.ses_other.updated, "2020-01-01T00:00:00.000Z",
                    "the sleeping session's row is recomputed");
  } finally {
    h.dispose();
  }
});

async function endQuietly(h) {
  h.bus.queue.push({ type: "session.execution.succeeded", data: { sessionID: h.sessionID } });
  if (h.bus.wake) { const wake = h.bus.wake; h.bus.wake = null; wake(); }
  await sleep(700); // longer than the gate's 500 ms wait for a late reply
}

test("a reply that asks the user a question is not continued", async () => {
  const h = await boot();
  try {
    await prompt(h, WORK);
    writeRow(h, asksFile(h), "port the passages module");
    h.setReply("The source has two versions. Which one do you want?");
    await endQuietly(h);
    assert.equal(h.synthetic.length, 0);
  } finally {
    h.dispose();
  }
});

test("the work list does not continue a child session", async () => {
  const h = await boot({
    session: "ses_child0002",
    info: { id: "ses_child0002", agent: "explore", parentID: "ses_parent0001" },
  });
  try {
    await prompt(h, WORK);
    writeRow(h, asksFile(h), "port the passages module");
    await endQuietly(h);
    assert.equal(h.synthetic.length, 0);
  } finally {
    h.dispose();
  }
});

test("a turn end from another project's session is ignored", async () => {
  const h = await boot({
    session: "ses_foreign01",
    info: { id: "ses_foreign01", agent: "build", location: { directory: "/somewhere/else" } },
  });
  try {
    await endQuietly(h);
    assert.equal(fs.existsSync(path.join(h.dir, ".opencode", "workforce", "issues",
                                         "index.json")), false);
  } finally {
    h.dispose();
  }
});

test("a finished spawn keeps the child's report, and the note leaves the system prompt alone",
  async () => {
  const h = await boot();
  try {
    await prompt(h, WORK);
    h.setReply("The child's report.");
    for (const [name, fn] of h.hooks.tool) {
      if (name !== "execute.after") continue;
      await fn({
        sessionID: SESSION, tool: "subagent", id: "c1", status: "completed",
        input: { agent: "explore", description: "look around", prompt: "look" },
        result: { metadata: { sessionID: "ses_kid", status: "running" } },
      });
    }
    const agent = () => JSON.parse(fs.readFileSync(path.join(h.dir, ".opencode", "workforce",
      "issues", SESSION + ".json"), "utf8")).issues[0].agents[0];
    assert.equal(agent().state, "running", "v2.6.6 completes the call at launch");
    h.ctx.session.get = async ({ sessionID }) => (sessionID === "ses_kid"
      ? { id: "ses_kid", agent: "explore", parentID: SESSION } : { id: SESSION, agent: "build" });
    h.bus.queue.push({ type: "session.execution.succeeded", data: { sessionID: "ses_kid" } });
    if (h.bus.wake) { const wake = h.bus.wake; h.bus.wake = null; wake(); }
    await waitFor(() => agent().state === "returned", "the child's hand-back");
    assert.equal(agent().report, "The child's report.");
    const result = { type: "tool-result", id: "c1", result: { type: "text", value: "launched" } };
    const request = { sessionID: SESSION, system: [],
                      messages: [{ role: "tool", content: [result] }] };
    for (const fn of h.hooks.context) await fn(request);
    assert.deepEqual(request.system, []);
    assert.equal(request.messages.length, 1, "the note rides the tool result");
    assert.match(request.messages[0].content[0].result.value,
                 /^launched[\s\S]*user's own words for the subagent call/);
    assert.equal(result.result.value, "launched", "the host's own copy is not edited");
  } finally {
    h.dispose();
  }
});

// The defect, measured on 0.7.0: the continuation was told only HOW MANY agents ran, so it ordered
// the first open row again, plan and work, while an agent held it: up to 25 paid turns a message.
async function spawnFor(h, order, n = 1) {
  await h.hooks.tool.find(([name]) => name === "execute.after")[1]({
    sessionID: h.sessionID, tool: "subagent", id: "call_" + n, status: "completed",
    input: { agent: "general", description: "the job", prompt: order },
    result: { metadata: { sessionID: "ses_kid000" + n, status: "running" }, output: {}, content: [] },
  });
}

function push(h, sessionID) {
  h.bus.queue.push({ type: "session.execution.succeeded", data: { sessionID } });
  if (h.bus.wake) { const wake = h.bus.wake; h.bus.wake = null; wake(); }
}

// Two rows of this message, on the file and on the record, as the session's own write lands them.
async function twoRows(h) {
  const file = asksFile(h);
  fs.writeFileSync(file, checklist("i1", [{ ask: "port the first module", status: "open" },
                                          { ask: "port the second module", status: "open" }]));
  await h.hooks.tool.find(([name]) => name === "execute.after")[1]({
    sessionID: h.sessionID, tool: "write", id: "call_0", status: "completed",
    input: { path: file }, result: { content: [] },
  });
}

test("a row a running agent holds is passed over, and taken once the agent is back", async () => {
  const h = await boot();
  try {
    await prompt(h, WORK);
    await twoRows(h);
    await spawnFor(h, "Do it.\nIssue: i1 items 1");
    await endTurn(h, 1);
    assert.match(h.synthetic[0].text, /1 open item\(s\).*port the second module/s);
    assert.doesNotMatch(h.synthetic[0].text, /port the first module/);

    const own = h.ctx.session.get;
    h.ctx.session.get = async (arg) => (arg.sessionID === "ses_kid0001"
      ? { id: arg.sessionID, agent: "general", parentID: h.sessionID } : own(arg));
    push(h, "ses_kid0001");
    h.setReply("Plan: port the second module by reading its source and writing the port.");
    await endTurn(h, 2);
    await endTurn(h, 3);
    assert.ok(h.synthetic.some((sent) => /port the first module/.test(sent.text)));
  } finally {
    h.dispose();
  }
});

test("two agents with the same description each hold their own row", async () => {
  const h = await boot();
  try {
    await prompt(h, WORK);
    await twoRows(h);
    await spawnFor(h, "Do it.\nIssue: i1 items 1", 1);
    await spawnFor(h, "Do it.\nIssue: i1 items 2", 2);
    const own = h.ctx.session.get;
    h.ctx.session.get = async (arg) => (/^ses_kid/.test(arg.sessionID)
      ? { id: arg.sessionID, agent: "general", parentID: h.sessionID } : own(arg));
    push(h, "ses_kid0002");
    await endTurn(h, 1);
    assert.match(h.synthetic[0].text, /port the second module/);
    assert.doesNotMatch(h.synthetic[0].text, /port the first module/);
  } finally {
    h.dispose();
  }
});

test("a helper that says it works on no row holds none", async () => {
  const h = await boot();
  try {
    await prompt(h, WORK);
    await twoRows(h);
    await spawnFor(h, "Look up where the reader lives.\nIssue: i1 items none");
    await endTurn(h, 1);
    assert.match(h.synthetic[0].text, /2 open item\(s\)/);
  } finally {
    h.dispose();
  }
});

test("a later message does not order the rows an earlier message's agent holds", async () => {
  const h = await boot();
  try {
    await prompt(h, WORK);
    await twoRows(h);
    await spawnFor(h, "Do it.\nIssue: i1 items 1, 2");
    await prompt(h, "And please write the changelog entry for this release while that one runs.");
    const written = JSON.parse(fs.readFileSync(asksFile(h), "utf8"));
    assert.equal(written.carried.length, 2, "both held rows are carried");
    push(h, h.sessionID);
    await sleep(300);
    assert.deepEqual(h.synthetic, [], "nothing is left to order, so no turn is paid for");
  } finally {
    h.dispose();
  }
});

test("the answer to a gate block is not checked as the plan", async () => {
  const h = await boot();
  try {
    await prompt(h, HISTORY);
    writeRow(h, asksFile(h), "port the passages module");
    await endTurn(h, 1); // the user turn is blocked
    await endTurn(h, 2); // its continuation reaches the work list, which asks for a plan
    assert.match(h.synthetic[1].text, /PLAN THIS ASK/);
    h.setReply("Plan: port the passages module by reading its source.");
    await endTurn(h, 3);
    assert.equal(h.synthetic[2].description, "owf gate: hearing", "the plan turn is judged");
    h.setReply("That channel does not apply here.");
    await endTurn(h, 4);
    assert.match(h.synthetic[3].text, /The ask you planned is: port the passages module/,
                 "the good plan is followed by the work, not by another plan");
  } finally {
    h.dispose();
  }
});

test("every prompt publishes the question-chooser rule", async () => {
  const h = await boot();
  try {
    await prompt(h, HISTORY);
    const rule = String(h.entries["owf.question"] || "");
    assert.match(rule, /question` tool/, "the rule names the host tool");
    assert.match(rule, /question chooser/, "the rule names the chooser the user sees");
  } finally {
    h.dispose();
  }
});

// HELD WORK (2026-12-30): "wait with the deploy until I say go". No status meant "wait", so the row
// stayed open and the plugin planned the deploy and then ordered it, with no further message.
const DEPLOY = "Deploy the server";
const ENDPOINT = "Add a health endpoint";
const HOLD = "Please add a health endpoint to the server. Wait with the deploy until I say go.";
const WAITS = "The endpoint is in. The deploy waits for your go.";

// The session writes a checklist with its write tool, as `twoRows` does.
async function writes(h, file, issue, items, carried = []) {
  fs.writeFileSync(file, JSON.stringify({ version: 1, issue, prompt: "", title: "t", items, carried }));
  await h.hooks.tool.find(([name]) => name === "execute.after")[1]({
    sessionID: h.sessionID, tool: "write", id: "call_w", status: "completed",
    input: { path: file }, result: { content: [] },
  });
}

function saved(h, id) {
  const file = path.join(h.dir, ".opencode", "workforce", "issues", h.sessionID + ".json");
  return JSON.parse(fs.readFileSync(file, "utf8")).issues.find((issue) => issue.id === id);
}

// A turn end after which nothing may be sent. The record is written first, so its time says when
// the end was handled, and the wait after it is for the work list, which runs last.
async function quietEnd(h, why = "nothing may be sent") {
  const before = h.synthetic.length;
  push(h, h.sessionID);
  await sleep(150);
  assert.deepEqual(h.synthetic.slice(before).map((sent) => sent.text), [], why);
}

async function heldDeploy(status = "held") {
  const h = await boot();
  await prompt(h, HOLD);
  await writes(h, asksFile(h), "i1", [{ ask: ENDPOINT, status: "done" }, { ask: DEPLOY, status }]);
  h.setReply(WAITS);
  return h;
}

test("a deploy the user holds is not planned or ordered at the turn end, or after a restart", async () => {
  const h = await heldDeploy();
  try {
    await quietEnd(h, "the held deploy was handed out");
    assert.equal(saved(h, "i1").state, "open", "the row stays on the list");
    h.dispose();
    const mod = await import(ENTRY);
    h.dispose = await mod.default.setup(h.ctx);
    await quietEnd(h, "a restart handed it out");
  } finally {
    h.dispose();
  }
});

test("the words a session uses for a wait order nothing; a word nobody knows stays open work", async () => {
  for (const status of ["on hold", "not yet", "waiting: user", "decision", "Held.", "held until I say go",
                        "held (type \"go\" to start it)"]) {
    const h = await heldDeploy(status);
    try {
      await quietEnd(h, status);
    } finally {
      h.dispose();
    }
  }
  const h = await heldDeploy("later");
  try {
    await endTurn(h, 1);
    assert.match(h.synthetic[0].text, /PLAN THIS ASK.*Deploy the server/s);
  } finally {
    h.dispose();
  }
});

test("a later message leaves held work alone, and counts none of it as open", async () => {
  const h = await heldDeploy();
  try {
    await quietEnd(h);
    await prompt(h, "what time is it?");
    assert.match(h.entries["owf.asks"], /"carried" holds 1 held item\(s\)/);
    assert.match(h.entries["owf.worklist"], /i1 .* held\n +held \(type "go" to start it\) {2}Deploy the server/);
    h.setReply("It is noon.");
    await quietEnd(h, "an unrelated message handed it out");
    const index = JSON.parse(fs.readFileSync(path.join(h.dir, ".opencode", "workforce", "issues",
                                                       "index.json"), "utf8"));
    const row = index.sessions[h.sessionID].open.find((issue) => issue.id === "i1");
    assert.equal(row.items_open, 0);
    assert.deepEqual(row.items, [{ ask: DEPLOY, status: "held" }], "still named as held");
  } finally {
    h.dispose();
  }
});

test("open rows beside a held one are planned and worked as before, and the held one is not next", async () => {
  const h = await boot();
  try {
    await prompt(h, HOLD);
    await writes(h, asksFile(h), "i1", [{ ask: DEPLOY, status: "held" }, { ask: ENDPOINT, status: "open" }]);
    await endTurn(h, 1);
    assert.match(h.synthetic[0].text, /1 open item\(s\)\. PLAN THIS ASK.*Add a health endpoint/s);
    h.setReply("Plan: add the health endpoint to the server file.");
    await endTurn(h, 2);
    assert.match(h.synthetic[1].text, /The ask you planned is: Add a health endpoint/);
    await writes(h, asksFile(h), "i1", [{ ask: DEPLOY, status: "held" }, { ask: ENDPOINT, status: "done" }]);
    h.setReply(WAITS);
    await quietEnd(h, "the batch moved on to the held row");
  } finally {
    h.dispose();
  }
});

test("a row marked held in its own plan turn is not planned again", async () => {
  const h = await boot();
  try {
    await prompt(h, WORK);
    await writes(h, asksFile(h), "i1", [{ ask: DEPLOY, status: "open" }]);
    await endTurn(h, 1);
    await writes(h, asksFile(h), "i1", [{ ask: DEPLOY, status: "held" }]);
    h.setReply("That one waits.");
    await quietEnd(h, "the plan check asked for the plan of a held row");
  } finally {
    h.dispose();
  }
});

test("no older copy of the list lifts a hold", async () => {
  const h = await boot();
  try {
    await prompt(h, WORK);
    const first = asksFile(h);
    await writes(h, first, "i1", [{ ask: DEPLOY, status: "open" }]);
    await endTurn(h, 1);
    await prompt(h, "Oh, and please wait with the deploy of the server until I say go.");
    // The second message's list carries the row as `open`; the session marks the first one.
    await writes(h, first, "i1", [{ ask: DEPLOY, status: "held" }]);
    await prompt(h, "thanks");
    const { carried } = JSON.parse(fs.readFileSync(asksFile(h), "utf8"));
    assert.equal(carried.find((row) => row.ask === DEPLOY).status, "held", "nor at the next message");
    h.setReply("Fine.");
    await quietEnd(h, "the older copy or the old plan handed it out");
    assert.equal(saved(h, "i1").items.find((row) => row.ask === DEPLOY).status, "held");
  } finally {
    h.dispose();
  }
});

test("a list rewritten with the open copy it had does not lift a hold set in another list", async () => {
  const h = await boot();
  try {
    await prompt(h, WORK);
    const first = asksFile(h);
    const rows = (done, deploy) => [{ ask: ENDPOINT, status: done }, { ask: DEPLOY, status: deploy }];
    await writes(h, first, "i1", rows("open", "open"));
    await prompt(h, "Oh, and please wait with the deploy of the server until I say go.");
    const copy = (status) => [{ issue: "i1", ask: ENDPOINT, status: "open" }, { issue: "i1", ask: DEPLOY, status }];
    const own = [{ ask: "wait with the deploy", status: "answered" }];
    const status = () => saved(h, "i1").items.find((row) => row.ask === DEPLOY).status;
    await writes(h, first, "i1", rows("open", "held"));
    await writes(h, asksFile(h), "i2", own, copy("open")); // the new message's list, with its old copy
    assert.equal(status(), "held");
    await writes(h, asksFile(h), "i2", own, copy("held"));
    await writes(h, asksFile(h), "i2", own, copy("open")); // the session takes its own mark back
    assert.equal(status(), "open");
    await writes(h, first, "i1", rows("open", "open"));
    await writes(h, asksFile(h), "i2", own, copy("held"));
    await writes(h, first, "i1", rows("done", "open")); // it ticks the endpoint in the older list
    assert.equal(status(), "held");
    assert.equal(saved(h, "i1").items.find((row) => row.ask === ENDPOINT).status, "done");
    h.setReply(WAITS);
    await quietEnd(h);
    assert.equal(status(), "held");
    h.dispose();
    const mod = await import(ENTRY);
    h.dispose = await mod.default.setup(h.ctx);
    await quietEnd(h, "a restart read the old copy again");
    assert.equal(status(), "held");
  } finally {
    h.dispose();
  }
});

// OpenCode 2.6.7: the input of `patch` is `{patchText}` alone, so like a shell call it names no path.
test("a shell or patch edit of an older list lifts no hold, at the turn end, the next message or a restart", async () => {
  for (const [tool, input] of [["shell", { command: "sed -i s/a/b/ list" }],
                               ["patch", { patchText: "*** Begin Patch\n*** End Patch" }]]) {
    for (const next of ["turn end", "message"]) {
      const h = await boot();
      try {
        await prompt(h, WORK);
        const first = asksFile(h);
        await writes(h, first, "i1", [{ ask: ENDPOINT, status: "open" }, { ask: DEPLOY, status: "open" }]);
        await prompt(h, "Oh, and please wait with the deploy of the server until I say go.");
        await writes(h, asksFile(h), "i2", [{ ask: "wait with the deploy", status: "answered" }],
                     [{ issue: "i1", ask: ENDPOINT, status: "open" }, { issue: "i1", ask: DEPLOY, status: "held" }]);
        await sleep(5);
        fs.writeFileSync(first, checklist("i1", [{ ask: ENDPOINT, status: "done" }, { ask: DEPLOY, status: "open" }]));
        await h.hooks.tool.find(([name]) => name === "execute.after")[1]({
          sessionID: h.sessionID, tool, id: "call_s", status: "completed", input, result: { content: [] } });
        const status = () => saved(h, "i1").items.map((row) => row.status);
        h.setReply(WAITS);
        if (next === "message") await prompt(h, "thanks");
        else await quietEnd(h, tool);
        assert.deepEqual(status(), ["done", "held"], tool + ", " + next);
        h.dispose();
        const mod = await import(ENTRY);
        h.dispose = await mod.default.setup(h.ctx);
        await quietEnd(h, tool + ", " + next + ", after a restart");
        assert.deepEqual(status(), ["done", "held"]);
      } finally {
        h.dispose();
      }
    }
  }
});

test("open set again in a list the plugin has corrected is the session's word", async () => {
  const h = await boot();
  try {
    await prompt(h, WORK);
    const first = asksFile(h);
    await writes(h, first, "i1", [{ ask: DEPLOY, status: "open" }]);
    await prompt(h, "Oh, and please wait with the deploy of the server until I say go.");
    const second = asksFile(h);
    const own = [{ ask: "wait with deploys", status: "standing" }]; // no finished row, which rewrites the file too
    const copy = [{ issue: "i1", ask: DEPLOY, status: "open" }];
    const status = () => saved(h, "i1").items[0].status;
    await writes(h, first, "i1", [{ ask: DEPLOY, status: "held" }]);
    await writes(h, second, "i2", own, copy);
    assert.equal(status(), "held");
    assert.equal(JSON.parse(fs.readFileSync(second, "utf8")).carried[0].status, "held", "the file says so");
    await writes(h, second, "i2", own, copy); // his go came through the question chooser
    assert.equal(status(), "open");
    h.setReply("On it.");
    await endTurn(h, 1);
    assert.match(h.synthetic[0].text, /PLAN THIS ASK.*Deploy the server/s);
  } finally {
    h.dispose();
  }
});

test("a row that waits for an agent is taken up again", async () => {
  const h = await heldDeploy("waiting");
  try {
    await endTurn(h, 1);
    assert.match(h.synthetic[0].text, /PLAN THIS ASK.*Deploy the server/s);
  } finally {
    h.dispose();
  }
});

test("the session frees a held row on the user's go, and an older held copy does not take it back", async () => {
  const h = await heldDeploy();
  try {
    await quietEnd(h);
    await prompt(h, "go");
    assert.match(h.entries["owf.asks"], /Set a held one to "open" only on his go/);
    await writes(h, asksFile(h), "i2", [{ ask: "go", status: "answered" }],
                 [{ issue: "i1", ask: DEPLOY, status: "open" }]);
    h.setReply("On it.");
    await endTurn(h, 1);
    assert.match(h.synthetic[0].text, /PLAN THIS ASK.*Deploy the server/s);
    await prompt(h, "thanks");
    const row = JSON.parse(fs.readFileSync(asksFile(h), "utf8")).carried.find((item) => item.ask === DEPLOY);
    assert.equal(row.status, "open");
  } finally {
    h.dispose();
  }
});

test("an agent that hands back brings no held work with it", async () => {
  const h = await heldDeploy();
  try {
    await spawnFor(h, "Look up the region.\nIssue: i1 items none");
    const own = h.ctx.session.get;
    h.ctx.session.get = async (arg) => (arg.sessionID === "ses_kid0001"
      ? { id: arg.sessionID, agent: "general", parentID: h.sessionID } : own(arg));
    push(h, "ses_kid0001");
    await sleep(100);
    await prompt(h, "<task-notification>agent done</task-notification>");
    assert.equal(h.entries["owf.askwords"], "", "the held request was given as the user's words");
    h.setReply("The agent found the region.");
    await quietEnd(h, "the hand-back handed it out");
  } finally {
    h.dispose();
  }
});

test("a promise to do held work on the user's go is not called in", async () => {
  const h = await heldDeploy();
  try {
    h.setReply("The endpoint is in. I'll do the deploy once you say go.");
    await quietEnd(h, "the promise was ordered");
    h.setReply("I'll fix the log line now.");
    await endTurn(h, 1);
    assert.match(h.synthetic[0].text, /You said you would/, "another promise still is");
  } finally {
    h.dispose();
  }
});
