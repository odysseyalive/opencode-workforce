// The classifier's own rules, on the committed table. The parity helper proves the JS and
// Python agree on a prompt set; these prove the rules a prompt set can miss: an injected
// preamble opens nothing, a statement about the world is not a question, a head-only kind
// cannot fire past character 400, and a request for an explanation is not a work order.

import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";

import { classifyPrompt, compileTable } from "../owf/plugin/classify.js";

const table = compileTable(JSON.parse(
  fs.readFileSync(new URL("../owf/data/task-kinds.json", import.meta.url), "utf8")
));

function kinds(prompt) {
  return classifyPrompt(prompt, table).kinds.map((hit) => hit.kind);
}

test("two kinds at once are both kept, in table order", () => {
  assert.deepEqual(kinds("why was this removed, and does it still work?"), [
    "history",
    "behaviour",
  ]);
});

test("injected preamble is not an ask", () => {
  assert.deepEqual(kinds("Stop hook feedback: why was this removed?"), []);
  assert.equal(classifyPrompt("Stop hook feedback: x", table).injected, true);
});

test("a statement about the world does not open hearing", () => {
  assert.deepEqual(
    kinds("the latest version is deprecated and any vestiges should be removed"),
    ["work"]
  );
  assert.deepEqual(kinds("what is the latest version of the plugin API?"), ["world"]);
});

test("a head-only kind cannot fire past character 400", () => {
  const long = "filler ".repeat(70) + " what went wrong here?";
  assert.deepEqual(kinds(long), []);
});

test("asking for an explanation is not a work order", () => {
  assert.deepEqual(kinds("can you tell me what this does?"), []);
});

test("a work order opens touch", () => {
  const result = classifyPrompt("please add a button to the page", table);
  assert.deepEqual(result.kinds.map((hit) => hit.kind), ["work"]);
  assert.deepEqual(result.senses, ["touch"]);
  assert.equal(result.kinds[0].juryOnly, true);
});
