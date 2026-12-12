// What this machine had available, and what the turn actually spent. The defect these rules
// answer, from `wf-widen:2382-2419`: a block reason that says "insufficient, try harder" hands
// the tunnel back to itself, and the widening is naming the instrument that was here and
// untouched. The other defect, from `wf-widen:603-627`: a stored list of what was available,
// believed over the machine, which was wrong twice.

import test from "node:test";
import assert from "node:assert/strict";

import {
  NAME_LIMIT,
  appendUnused,
  listInstruments,
  unusedInstruments,
  unusedNote,
  usedNames,
} from "../owf/plugin/instruments.js";

const TREE = {
  "/cfg/agents": ["code-design-advisor.md", "owf-juror.md", ".DS_Store"],
  "/cfg/skills": ["blueprint", "text-eval", ".keep"],
  "/proj/agents": ["engineering.md"],
  "/proj/skills": ["blueprint", "local-skill"],
};

const readdir = (dir) => {
  if (!(dir in TREE)) throw new Error("ENOENT: " + dir);
  return TREE[dir];
};

const counts = (over) => Object.assign({ sight: 0, hearing: 0, taste: 0, touch: 0 }, over || {});

test("agents and skills are read from both roots, by bare name, deduped", () => {
  const found = listInstruments(["/cfg", "/proj"], readdir);
  assert.deepEqual(found.agents, ["code-design-advisor", "owf-juror", "engineering"]);
  assert.deepEqual(found.skills, ["blueprint", "text-eval", "local-skill"]);
});

test("a root this machine does not have is skipped, not thrown", () => {
  const found = listInstruments(["/missing", "/cfg"], readdir);
  assert.deepEqual(found.agents, ["code-design-advisor", "owf-juror"]);
});

test("what the turn spent is read off its tool parts", () => {
  const messages = [
    { type: "assistant", content: [
      { type: "tool", name: "subagent", state: { input: { agent: "owf-juror" } } },
      { type: "tool", name: "skill", state: { input: { name: "text-eval" } } },
      { type: "tool", name: "read", state: { input: { path: "notes.md" } } },
    ] },
  ];
  assert.deepEqual(usedNames(messages), ["owf-juror", "text-eval"]);
});

test("an instrument the turn spent is not named as available", () => {
  const unused = unusedInstruments(
    { agents: ["owf-juror", "engineering"], skills: ["text-eval"] },
    ["engineering"]
  );
  assert.deepEqual(unused.agents, ["owf-juror"]);
  assert.deepEqual(unused.skills, ["text-eval"]);
});

test("the note names the agents and skills by name", () => {
  const lines = unusedNote({ agents: ["owf-juror"], skills: ["text-eval"] }, counts({ hearing: 1 }));
  assert.equal(lines.length, 2);
  assert.match(lines[0], /1 agent\(s\) available: owf-juror/);
  assert.match(lines[1], /1 skill\(s\) installed: text-eval/);
});

test("the hearing line appears only when the turn recorded no hearing", () => {
  const silent = unusedNote({ agents: [], skills: [] }, counts());
  assert.equal(silent.length, 1);
  assert.match(silent[0], /no web search, no web fetch, no spawned reader/);
  assert.deepEqual(unusedNote({ agents: [], skills: [] }, counts({ hearing: 2 })), []);
});

test("a long registry is clipped to the names the source prints", () => {
  const many = [];
  for (let index = 0; index < NAME_LIMIT + 4; index += 1) many.push("skill-" + index);
  const lines = unusedNote({ agents: [], skills: many }, counts({ hearing: 1 }));
  assert.equal(lines[0].split(", ").length, NAME_LIMIT);
  assert.match(lines[0], new RegExp(NAME_LIMIT + 4 + " skill"));
});

test("a turn that left nothing to name keeps its own words", () => {
  const text = "The evidence does not support the reply's claim.";
  assert.equal(appendUnused(text, { agents: [], skills: [] }, counts({ hearing: 1 })), text);
});

test("a turn with an untouched instrument is handed it by name", () => {
  const text = appendUnused("Correct the claim.", { agents: ["owf-juror"], skills: [] },
                            counts({ hearing: 1 }));
  assert.match(text, /On this machine, unused:/);
  assert.match(text, /owf-juror/);
});
