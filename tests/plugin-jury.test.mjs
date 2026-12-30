// The jury through the plugin's own entry: a real turn end, a stand-in host, and a stand-in
// `opencode` that writes down what the juror was handed. `record.test.mjs` proves the record from
// values and cannot fail when the wiring in `index.js` is taken out; this file does.

import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";

const BIN = fs.mkdtempSync(path.join(os.tmpdir(), "owf-jury-bin-"));
const SEEN = path.join(BIN, "seen.json");
fs.writeFileSync(path.join(BIN, "opencode"), `#!${process.execPath}
const fs = require("node:fs"), path = require("node:path");
const prompt = process.argv[process.argv.length - 1];
const file = (/is in the file (.+?) \\. Where/.exec(prompt) || [])[1] || "";
const seen = { prompt, file };
if (file) {
  seen.mode = (fs.statSync(file).mode & 0o777).toString(8);
  seen.text = fs.readFileSync(file, "utf8");
  seen.ignore = fs.readFileSync(path.join(path.dirname(file), ".gitignore"), "utf8");
}
fs.writeFileSync(${JSON.stringify(SEEN)}, JSON.stringify(seen));
console.log(JSON.stringify({ type: "text", part: { text: "ok: yes\\nreason: it ran\\nnotes: none" } }));
`, { mode: 0o755 });
process.env.PATH = BIN + path.delimiter + process.env.PATH;
process.env.OWF_JURY = "on";
process.env.OWF_GATE = "off";
process.env.OWF_HEAVY = "off";
process.env.OWF_DISPATCH = "off";
process.env.OWF_TZ = "off";
process.env.OWF_WORKLIST_CONTINUE = "off";
process.env.OWF_BIN = path.join(BIN, "none");
const { default: plugin } = await import("../owf/plugin/index.js");
test.after(() => fs.rmSync(BIN, { recursive: true, force: true }));

const ASK = "Please port the passages module from the source into this project now.";
const user = (text) => ({ type: "user", text });
const said = (text) => ({ type: "assistant", content: [{ type: "text", text }] });
const call = (id, command, output) => ({ type: "assistant", content: [{ type: "tool", id, name: "shell",
  state: { status: "completed", input: { command },
           content: output ? [{ type: "text", text: output }] : [] } }] });

// One judged turn after `prompts` admitted prompts. `prepare` gets the project folder first.
async function judged({ messages, info, prompts, results, prepare, rows }) {
  fs.rmSync(SEEN, { force: true });
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "owf-jury-"));
  if (prepare) prepare(dir);
  const hooks = [];
  const on = (name, fn) => hooks.push([name, fn]);
  const sessionID = "ses_jury0001";
  let wake = null;
  const ctx = {
    location: { directory: dir }, storage: { get: async () => null, set: async () => {} },
    shell: { hook: on }, permission: { hook: on }, tool: { hook: on }, skill: { list: async () => [] },
    session: { hook: on, context: async () => messages, synthetic: async () => {},
               get: async () => Object.assign({ id: sessionID, agent: "build",
                                                model: { providerID: "a", id: "b" } }, info),
               instructions: { entry: { put: async () => {} } } },
    event: { subscribe: async function* ({ signal }) {
      await new Promise((resolve) => { wake = resolve; signal.addEventListener("abort", resolve); });
      if (!signal.aborted) yield { type: "session.execution.succeeded", data: { sessionID } };
    } },
  };
  const dispose = await plugin.setup(ctx);
  const jury = path.join(dir, ".opencode", "workforce", "jury");
  const verdict = path.join(jury, sessionID + ".jsonl");
  try {
    for (const text of prompts || [ASK]) {
      for (const [name, fn] of hooks) if (name === "prompt") await fn({ sessionID, prompt: { text } });
    }
    if (rows) {
      fs.writeFileSync(path.join(dir, ".opencode", "workforce", "asks", sessionID + ".i1.json"),
                       JSON.stringify({ version: 1, issue: "i1", items: rows, carried: [] }));
    }
    for (const row of results || []) {
      for (const [name, fn] of hooks) {
        if (name === "execute.after") await fn(Object.assign({ sessionID, tool: "shell", status: "completed" }, row));
      }
    }
    wake();
    // Through a link the verdict is not written either, so there the juror's own mark is the end.
    const done = prepare ? SEEN : verdict;
    for (let tries = 0; !fs.existsSync(done) && tries < 500; tries += 1) {
      await new Promise((resolve) => setTimeout(resolve, 10));
    }
    if (prepare) await new Promise((resolve) => setTimeout(resolve, 100));
    else assert.equal(JSON.parse(fs.readFileSync(verdict, "utf8")).verdict.ok, "yes");
    return Object.assign(JSON.parse(fs.readFileSync(SEEN, "utf8")), { left: fs.existsSync(jury) ? fs.readdirSync(jury) : [], dir });
  } finally {
    dispose();
    fs.rmSync(dir, { recursive: true, force: true });
  }
}

test("the juror gets the whole session, and a private file that is gone after the verdict", async () => {
  const seen = await judged({ messages: [user("run it"), call("c1", "npm test", "42 passed"), said("Passed."),
                                         user(ASK), said("Done.")], prompts: ["run it", ASK] });
  assert.match(seen.prompt, /whole session: yes\n/);
  assert.match(seen.prompt, /42 passed/);
  assert.match(seen.text, /3 RESULT \(completed\) \| 42 passed/);
  assert.equal(seen.mode, "600");
  assert.match(seen.ignore, /^\*\.record\.txt$/m);
  assert.deepEqual(seen.left.sort(), [".gitignore", "ses_jury0001.jsonl"]);
});

test("a fork, and prompts the session no longer holds, reach the juror as gaps", async () => {
  const messages = [user(ASK), said("Done.")];
  const fork = await judged({ messages, info: { fork: { sessionID: "ses_other" } } });
  assert.match(fork.prompt, /whole session: no, the session is a fork/);
  const reverted = await judged({ messages, prompts: ["first, please look at the readme", ASK] });
  assert.match(reverted.prompt, /whole session: no, earlier messages were taken back/);
});

test("an output only the plugin holds goes to the call it belongs to", async () => {
  const seen = await judged({ messages: [user(ASK), call("c1", "npm run lint"), call("c2", "npm test"), said("Done.")],
    results: [{ id: "c2", input: { command: "npm test" }, result: { content: [{ type: "text", text: "42 passed" }] } }] });
  assert.match(seen.prompt, /3 RESULT \(completed\): \(none\)\n/);
  assert.match(seen.prompt, /5 RESULT \(completed\): 42 passed\n/);
  const long = await judged({ messages: [user(ASK), call("c1", "npm test"), said("Done.")],
    results: [{ id: "c1", input: { command: "npm test" },
                result: { content: [{ type: "text", text: "x".repeat(5000) + " 1 failed" }] } }] });
  assert.match(long.prompt, /3 RESULT \(completed, CUT BY THE HOST\): x/, "the plugin keeps 4,000 characters");
  assert.match(long.prompt, /whole session: yes, except what the host cut from 1 output/);
});

test("the juror is told that a held row waits for the user", async () => {
  const seen = await judged({ messages: [user(ASK), said("The port is in. The deploy waits for your go.")],
    rows: [{ ask: "port it", status: "open" }, { ask: "deploy it", status: "held" }] });
  assert.match(seen.prompt, /deploy it.*held: the user said to wait with it/);
  assert.match(seen.prompt, /port it.*"open"/);
});

test("a jury folder reached through a link gets no session file", async () => {
  for (const linked of [[".opencode"], [".opencode", "workforce"], [".opencode", "workforce", "jury"]]) {
    const outside = fs.mkdtempSync(path.join(os.tmpdir(), "owf-outside-"));
    const written = [];
    const seen = await judged({ messages: [user(ASK), said("Done.")], prepare: (dir) => {
      const link = path.join(dir, ...linked);
      fs.mkdirSync(path.dirname(link), { recursive: true });
      fs.symlinkSync(outside, link);
    } });
    for (const name of fs.readdirSync(outside, { recursive: true })) {
      if (/record\.txt|gitignore/.test(name) && /jury|^\.gitignore$|^ses_/.test(name)) written.push(name);
    }
    fs.rmSync(outside, { recursive: true, force: true });
    assert.equal(seen.file, "", linked.join("/"));
    assert.deepEqual(written, []);
    assert.match(seen.prompt, /A cut item cannot be opened here/);
  }
});

test("a session of 400 MB is judged without filling the memory or the project", async () => {
  const block = "a line that a tool printed, over and over again\n".repeat(20000); // 1 MB, held once
  const messages = [];
  for (let n = 0; n < 400; n += 1) messages.push(user("step " + n), call("c" + n, "run " + n, block), said("done " + n));
  messages.push(user(ASK), call("last", "npm test", "42 passed"), said("Done."));
  const before = process.memoryUsage().rss;
  const start = Date.now();
  const seen = await judged({ messages });
  assert.ok(Date.now() - start < 8000, "took " + (Date.now() - start) + " ms");
  const grown = Math.round((process.memoryUsage().rss - before) / 1048576);
  assert.ok(grown < 500, "grew by " + grown + " MB");
  assert.ok(seen.text.length < 24 * 1024 * 1024);
  assert.match(seen.prompt, /42 passed/);
  assert.match(seen.prompt, /whole session: no, the oldest/);
});
