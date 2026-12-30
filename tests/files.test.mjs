// The files of the workforce's own state in a project. The defect, in every release up to 0.8.0: a
// clone can bring a link, and the plugin wrote its state through it over a file of the user's.

import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { execFileSync } from "node:child_process";

import { appendState, readState, stateFolder, takeRefusals, writeState } from "../owf/plugin/files.js";

const PLUGIN = new URL("../owf/plugin/", import.meta.url);
const HOME = fs.realpathSync(fs.mkdtempSync(path.join(os.tmpdir(), "owf-files-")));
Object.assign(process.env, { HOME, XDG_CONFIG_HOME: path.join(HOME, "x"), GIT_CONFIG_GLOBAL: "/dev/null",
  OWF_JURY: "off", OWF_HEAVY: "off", OWF_BIN: path.join(HOME, "none") });
const { default: plugin } = await import("../owf/plugin/index.js");
test.after(() => fs.rmSync(HOME, { recursive: true, force: true }));

let count = 0;
function project() {
  count += 1;
  const root = path.join(HOME, "p" + count);
  const mine = path.join(HOME, "mine" + count);
  fs.mkdirSync(path.join(root, ".opencode", "workforce"), { recursive: true });
  fs.writeFileSync(mine, "MINE");
  return { root, mine, at: (...names) => path.join(root, ".opencode", "workforce", ...names) };
}

function link(target, at) {
  fs.mkdirSync(path.dirname(at), { recursive: true });
  fs.symlinkSync(target, at);
}

test("a whole file replaces a link, and an append through one is refused", () => {
  const p = project();
  link(p.mine, p.at("issues", "index.json"));
  writeState(p.at("issues", "index.json"), "ours");
  assert.equal(readState(p.at("issues", "index.json")), "ours");
  link(p.mine, p.at("flags.jsonl"));
  assert.throws(() => appendState(p.at("flags.jsonl"), "ours\n"));
  link(path.join(HOME, "not-there" + count), p.at("ledger", "s.jsonl"));
  assert.throws(() => appendState(p.at("ledger", "s.jsonl"), "ours\n"));
  assert.equal(fs.existsSync(path.join(HOME, "not-there" + count)), false, "a dangling link makes no file");
  assert.equal(fs.readFileSync(p.mine, "utf8"), "MINE");
  assert.deepEqual(fs.readdirSync(p.at("issues")), ["index.json"], "no temporary file is left");
});

test("a state file that is a link is not read, so the user's file does not end up in the project", () => {
  const p = project();
  link(p.mine, p.at("issues", "index.json"));
  assert.throws(() => readState(p.at("issues", "index.json")));
  link(HOME, p.at("asks"));
  assert.throws(() => readState(p.at("asks", "mine" + count)));
});

test("a linked folder at workforce or below is refused, and a linked .opencode is not", () => {
  const p = project();
  const outside = path.join(HOME, "outside");
  fs.mkdirSync(outside);
  link(outside, p.at("asks"));
  const q = path.join(HOME, "q", ".opencode", "workforce");
  link(outside, q);
  for (const file of [p.at("asks", "x.json"), path.join(q, "issues", "x.json")]) {
    for (const write of [writeState, appendState]) assert.throws(() => write(file, "ours"), /is a link/);
    assert.throws(() => stateFolder(path.dirname(file)), /is a link/);
  }
  assert.deepEqual(fs.readdirSync(outside), []);
  fs.mkdirSync(path.join(HOME, "own"));
  link(outside, path.join(HOME, "own", ".opencode"));
  writeState(path.join(HOME, "own", ".opencode", "workforce", "asks", "x.json"), "ours");
  assert.equal(fs.readFileSync(path.join(outside, "workforce", "asks", "x.json"), "utf8"), "ours");
});

test("an append makes its folder and keeps what is there, and a private file is private", () => {
  const p = project();
  appendState(p.at("ledger", "s.jsonl"), "a\n");
  appendState(p.at("ledger", "s.jsonl"), "b\n");
  assert.equal(readState(p.at("ledger", "s.jsonl")), "a\nb\n");
  writeState(p.at("jury", "s.record.txt"), "x", 0o600);
  assert.equal(fs.statSync(p.at("jury", "s.record.txt")).mode & 0o777, 0o600);
});

test("a refusal is said once, to the project it is in", () => {
  const p = project();
  const other = project();
  link(p.mine, p.at("flags.jsonl"));
  for (let n = 0; n < 3; n += 1) assert.throws(() => appendState(p.at("flags.jsonl"), "x"));
  assert.deepEqual(takeRefusals(other.root), []);
  assert.deepEqual(takeRefusals(p.root), [path.join(".opencode", "workforce", "flags.jsonl")]);
  assert.throws(() => appendState(p.at("flags.jsonl"), "x"));
  assert.deepEqual(takeRefusals(p.root), []);
});

test("no other file of the plugin writes", () => {
  for (const name of fs.readdirSync(PLUGIN).filter((file) => file.endsWith(".js") && file !== "files.js")) {
    const text = fs.readFileSync(new URL(name, PLUGIN), "utf8");
    assert.doesNotMatch(text, new RegExp("\\bfs(?:\\.promises)?\\.(?:writeFile|appendFile|write|writev|open|mkdir|" +
      "mkdtemp|rename|copyFile|cp|symlink|link|truncate|createWriteStream|chmod|utimes)(?:Sync)?\\("), name);
  }
});

// One prompt and one turn end in `root`, through the plugin's own entry.
async function turn(root, prompts = 1) {
  const hooks = [];
  const on = (name, fn) => hooks.push([name, fn]);
  const sessionID = "ses_link000" + count;
  const said = [];
  let sent = 0;
  let wake = null;
  const stop = await plugin.setup({
    location: { directory: root }, storage: { get: async () => null, set: async () => {} },
    shell: { hook: on }, permission: { hook: on }, tool: { hook: on }, skill: { list: async () => [] },
    session: { hook: on, synthetic: async () => { sent += 1; }, get: async () => ({ id: sessionID, agent: "build" }),
               context: async () => [{ type: "user", text: "x" },
                                     { type: "assistant", content: [{ type: "text", text: "It was removed." }] }],
               instructions: { entry: { put: async (entry) => { if (entry.key === "owf.links") said.push(entry.value); } } } },
    event: { subscribe: async function* ({ signal }) {
      await new Promise((resolve) => { wake = resolve; signal.addEventListener("abort", resolve); });
      if (!signal.aborted) yield { type: "session.execution.succeeded", data: { sessionID } };
    } },
  });
  try {
    for (let n = 0; n < prompts; n += 1) {
      for (const [name, fn] of hooks) {
        if (name === "prompt") await fn({ sessionID, prompt: { text: "Why was the passages module removed from this project after the port landed?" } });
      }
    }
    wake();
    for (let tries = 0; !sent && tries < 300; tries += 1) await new Promise((resolve) => setTimeout(resolve, 10));
  } finally {
    stop();
  }
  return { sent, said };
}

test("a clone's links lose the user no file, do not stop the turn, and are told once", async () => {
  const p = project();
  link(p.mine, p.at("issues", "index.json"));
  link(p.mine, p.at("flags.jsonl"));
  const ends = await turn(p.root, 2);
  assert.equal(ends.sent, 1, "the turn end was still judged");
  assert.equal(fs.readFileSync(p.mine, "utf8"), "MINE");
  assert.equal(JSON.parse(readState(p.at("issues", "index.json"))).version, 1);
  assert.doesNotMatch(ends.said.join(""), /index\.json/, "that link is gone, so it is not told");

  const q = project();
  const outside = path.join(HOME, "outside" + count);
  fs.mkdirSync(outside);
  for (const name of ["ledger", "asks", "issues", "widen", "jury", "jobs", "work"]) link(outside, q.at(name));
  const told = await turn(q.root, 3);
  assert.equal(told.sent, 1);
  assert.deepEqual(fs.readdirSync(outside), []);
  assert.equal(told.said.filter(Boolean).length, 1);
  assert.match(told.said.find(Boolean), /\.opencode\/workforce\/ledger.* is a link|links/);
  assert.match(told.said.find(Boolean), /Nothing was written/);
});
