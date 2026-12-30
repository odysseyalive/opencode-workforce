// plugin-asks — the checklist the session writes must land on its issue record.
//
// The defect this file exists to prevent, reported by the handoff of 2026-12-11: issues
// i23 to i29 of one session showed `items_open: 0` in `issues/index.json` and their record
// held only the plugin's fallback row, while the checklist files on disk held the rows the
// session had written. The rows the session wrote were lost, so the next message could not
// see them and the display had nothing to show.
//
// The unit tests in `asks.test.mjs` prove `absorbFile` from a parsed file. They cannot fail
// when the wiring that calls it is removed, and that wiring is what was missing. So this
// file drives `owf/plugin/index.js` through its three real arrival paths with a fake host:
//
//   1. the tool write, which is the primary path (`isAsksWrite` -> `absorbFile`),
//   2. the turn end, which is the net under a write the tool hook cannot see (a shell write),
//   3. the next prompt, which is the net under a write that arrives after its own turn ended
//      (a plugin reload, or a slow turn). `lateMarks` reads every file this session wrote.
//
// The host is a stub: the plugin's own hooks are called the way the measured host calls
// them (F5/F7/F9), and the only things stubbed are the six ctx surfaces `index.js` uses.

import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";

const HERE = path.dirname(new URL(import.meta.url).pathname);
const ENTRY = path.resolve(HERE, "..", "owf", "plugin", "index.js");

// Read by `index.js` at import time. The gate and the jury are observers of a turn; this
// file is about the checklist, and a juror would spawn a real session.
process.env.OWF_GATE = "off";
process.env.OWF_JURY = "off";
process.env.OWF_DISPATCH = "off";
process.env.OWF_TZ = "off";
process.env.OWF_BIN = path.join(os.tmpdir(), "owf-does-not-exist");

const SESSION = "ses_asks0001";

function sleep(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

// A fake host: the hook points `index.js` registers, an instruction store, and an event
// bus the test pushes `session.execution.succeeded` onto (F9 measured that event name).
function host() {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "owf-asks-"));
  fs.mkdirSync(path.join(dir, ".opencode"), { recursive: true });
  const hooks = { prompt: [], tool: [], context: [], perm: [], shell: [] };
  const entries = {};
  const bus = { queue: [], wake: null, closed: false };

  const ctx = {
    location: { directory: dir },
    storage: { get: async () => null, set: async () => {} },
    shell: { hook: (name, fn) => hooks.shell.push([name, fn]) },
    permission: { hook: (name, fn) => hooks.perm.push([name, fn]) },
    tool: { hook: (name, fn) => hooks.tool.push([name, fn]) },
    session: {
      hook: (name, fn) => hooks[name].push(fn),
      get: async () => ({ id: SESSION, agent: "build" }),
      context: async () => [],
      synthetic: async () => {},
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
  return { dir, hooks, entries, bus, ctx, dispose: null };
}

async function boot() {
  const h = host();
  const mod = await import(ENTRY);
  h.dispose = await mod.default.setup(h.ctx);
  return h;
}

async function prompt(h, text) {
  for (const fn of h.hooks.prompt) {
    await fn({ sessionID: SESSION, prompt: { text } });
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

const ROWS = [
  { ask: "read the source", status: "done" },
  { ask: "write the port", status: "open" },
];

function issueFile(h) {
  return path.join(h.dir, ".opencode", "workforce", "issues", SESSION + ".json");
}

function issue(h, id) {
  try {
    const data = JSON.parse(fs.readFileSync(issueFile(h), "utf8"));
    return (data.issues || []).find((row) => row.id === (id || "i1")) || null;
  } catch (error) {
    return null;
  }
}

function indexRow(h) {
  try {
    const data = JSON.parse(fs.readFileSync(
      path.join(h.dir, ".opencode", "workforce", "issues", "index.json"), "utf8"));
    return ((data.sessions || {})[SESSION] || {}).open || [];
  } catch (error) {
    return [];
  }
}

// A hook call is asynchronous and the turn end is an event on a subscription, so the
// assertion waits for the record rather than for a fixed number of milliseconds.
async function waitFor(read, what) {
  for (let tries = 0; tries < 200; tries += 1) {
    const value = read();
    if (value) return value;
    await sleep(10);
  }
  assert.fail("timed out waiting for " + what);
}

async function endTurn(h) {
  h.bus.queue.push({ type: "session.execution.succeeded", data: { sessionID: SESSION } });
  if (h.bus.wake) { const wake = h.bus.wake; h.bus.wake = null; wake(); }
  // The subscription handles the event on its own turn; give it the same 2 s ceiling.
  await sleep(60);
}

function rowsOn(found) {
  return (found.items || []).map((item) => item.status + " " + item.ask);
}

test("a checklist written through the write tool lands on its issue and the finished row leaves the file", async () => {
  const h = await boot();
  try {
    await prompt(h, "Please port the passages module from the source into this project now.");
    const file = asksFile(h);
    assert.ok(file, "the prompt names the checklist file");
    assert.equal(issue(h).items.filter((item) => item.fallback).length, 1,
                 "the message opens with its fallback row");

    fs.writeFileSync(file, checklist("i1", ROWS));
    for (const [, fn] of h.hooks.tool) {
      await fn({ sessionID: SESSION, tool: "write", status: "completed",
                 input: { path: file, content: checklist("i1", ROWS) }, result: "" });
    }

    const found = await waitFor(() => {
      const row = issue(h);
      return row && !row.items.some((item) => item.fallback) ? row : null;
    }, "the write to absorb onto i1");
    assert.deepEqual(rowsOn(found), ["done read the source", "open write the port"],
                     "both rows land, and the plugin's fallback is gone");
    assert.equal(found.title, "the work", "the title the session gave the issue lands too");
    assert.ok(found.state === "open", "one row still open keeps the issue open");

    // The file is the list the session prints, so the finished row leaves it after the
    // absorb while the record keeps it for the close-out.
    const left = JSON.parse(fs.readFileSync(file, "utf8")).items;
    assert.deepEqual(left.map((item) => item.status), ["open"],
                     "the finished row is dropped from the file, not from the record");
    assert.equal(indexRow(h)[0].items_open, 1, "the index counts the open row");
  } finally {
    h.dispose();
  }
});

test("a checklist written where no tool hook can see it still lands at the turn end", async () => {
  const h = await boot();
  try {
    await prompt(h, "Please port the passages module from the source into this project now.");
    const file = asksFile(h);
    // A shell heredoc writes the same file and fires no `execute.after` for a write: the
    // turn end is the net that reads it.
    fs.writeFileSync(file, checklist("i1", ROWS));

    await endTurn(h);
    const found = await waitFor(() => {
      const row = issue(h);
      return row && !row.items.some((item) => item.fallback) ? row : null;
    }, "the turn end to absorb the checklist");
    assert.deepEqual(rowsOn(found), ["done read the source", "open write the port"]);
    assert.equal(found.state, "open");
  } finally {
    h.dispose();
  }
});

test("a checklist written after its turn ended lands at the next prompt and the index counts it", async () => {
  const h = await boot();
  try {
    await prompt(h, "Please port the passages module from the source into this project now.");
    const file = asksFile(h);
    await endTurn(h);

    // The turn ended before the session wrote its list: the plugin was reloaded, or the
    // write came at the very end of the turn. `lateMarks` reads every file this session
    // wrote at the next submit, which is the source's `late_marks`.
    fs.writeFileSync(file, checklist("i1", ROWS));
    await prompt(h, "Now add the tests for the port and run them once to report the count.");

    const found = await waitFor(() => {
      const row = issue(h, "i1");
      return row && !row.items.some((item) => item.fallback) ? row : null;
    }, "the next prompt to absorb the late checklist");
    assert.deepEqual(rowsOn(found), ["done read the source", "open write the port"]);

    const open = indexRow(h).find((row) => row.id === "i1");
    assert.ok(open, "the index still lists i1 as open");
    assert.equal(open.items_open, 1,
                 "the index counts the row the session wrote, not zero (the reported defect)");
  } finally {
    h.dispose();
  }
});

test("a question call queues the user's own words for the next request", async () => {
  const h = await boot();
  try {
    await prompt(h, "Please port the passages module from the source into this project now.");
    for (const [, fn] of h.hooks.tool) {
      await fn({ sessionID: SESSION, tool: "question", status: "completed",
                 input: { question: "Which module?" }, result: "" });
    }
    const request = { sessionID: SESSION, system: [], messages: [] };
    for (const fn of h.hooks.context) await fn(request);
    const text = request.messages.map((message) => message.content[0].text).join("\n");
    assert.match(text, /The user's own words for the question call/);
    assert.match(text, /passages module/);
  } finally {
    h.dispose();
  }
});

test("a short message keeps its row through later messages until the session marks it", async () => {
  const h = await boot();
  try {
    await prompt(h, "then you had better move them over to the handoff");
    assert.ok(issue(h), "a ten-word message opened no issue");
    assert.match(h.entries["owf.asks"], /recorded as "i1"/);
    assert.ok(!h.entries["owf.asks.rules"], "a short message got the full checklist text");
    await endTurn(h);

    await prompt(h, "continue from the last handoff");
    assert.match(h.entries["owf.asks"], /No status was written for i1:/);
    await endTurn(h);
    await prompt(h, "[agent-msg from=dev 17:27Z] (no reply) dev finished the turn your message " +
                 "started and didn't reply.");
    assert.equal(issue(h, "i3"), null, "a no-reply notice opened an issue");
    assert.doesNotMatch(h.entries["owf.asks"], /for i1/, "the reminder was given twice");

    // Rows written for a later message close neither of the two before it.
    await prompt(h, "Please port the passages module from the source into this project now.");
    const file = asksFile(h);
    fs.writeFileSync(file, checklist("i3", ROWS));
    await endTurn(h);
    await waitFor(() => (issue(h, "i3") || { items: [] }).items.length === 2, "the rows to land");
    for (const id of ["i1", "i2"]) {
      assert.deepEqual([id, issue(h, id).state, issue(h, id).items[0].status], [id, "open", "open"]);
      assert.equal(indexRow(h).find((row) => row.id === id).items_open, 1);
    }

    const data = JSON.parse(fs.readFileSync(file, "utf8"));
    data.carried = [{ issue: "i1", status: "done",
                      ask: "then you had better move them over to the handoff" }];
    fs.writeFileSync(file, JSON.stringify(data));
    await endTurn(h);
    await waitFor(() => issue(h, "i1").state === "closed", "the session's mark to close i1");
    assert.equal(issue(h, "i2").state, "open");
  } finally {
    h.dispose();
  }
});

test("a message of another session stays open until this session marks it, and is asked about once", async () => {
  const h = await boot();
  try {
    await prompt(h, "[agent-msg from=dev 10:00Z] Please rename the helper in the parser and tell me the commit.");
    await endTurn(h);
    const told = [];
    for (const text of ["yes, go on", "and the second one", "thanks"]) {
      await prompt(h, text);
      told.push(String(h.entries["owf.asks"]).includes("No status was written for i1"));
      await endTurn(h);
    }
    assert.deepEqual(told, [true, false, false], "asked about once");
    const first = issue(h, "i1");
    assert.equal(first.state, "open");
    assert.equal(first.items[0].status, "open");
  } finally {
    h.dispose();
  }
});
