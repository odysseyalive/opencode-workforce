// The classifier on five prompts, one task kind each.
//
// 5.8: the fixture's expected kind and sense are the upstream's own values
// (tests/fixtures/classifier-prompts.json, from wf-task-tag 9f97ce96), so this test is not
// the table checked against itself. tests/parity_task_kinds.py re-runs the real Python
// classifier on the same five and fails if an expected value drifts.

import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import { fileURLToPath } from "node:url";

import { classifyPrompt, loadTable } from "../owf/plugin/classify.js";

const FIXTURE = fileURLToPath(new URL(
  "./fixtures/classifier-prompts.json", import.meta.url));
const table = loadTable();
const fixture = JSON.parse(fs.readFileSync(FIXTURE, "utf8"));

for (const item of fixture.cases) {
  test(`"${item.prompt}" is ${item.kind} and opens ${item.sense}`, () => {
    const result = classifyPrompt(item.prompt, table);
    assert.equal(result.injected, false);
    assert.deepEqual(result.kinds.map((hit) => hit.kind), [item.kind],
                     "exactly one kind was expected");
    assert.deepEqual(result.senses, [item.sense]);
    assert.equal(result.kinds[0].sense, item.sense);
  });
}

test("the fixture names its upstream commit and covers five distinct kinds", () => {
  assert.equal(fixture.commit, "9f97ce96");
  const kinds = new Set(fixture.cases.map((item) => item.kind));
  assert.equal(fixture.cases.length, 5);
  assert.equal(kinds.size, 5);
});

test("no fixture prompt is read as an injected preamble", () => {
  for (const item of fixture.cases) {
    assert.equal(classifyPrompt(item.prompt, table).injected, false);
  }
});
