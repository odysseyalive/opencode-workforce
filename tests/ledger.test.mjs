// The ledger's counting rules, without a host. Each case is a rule that would otherwise
// drift silently: a failed command counted as success, a write counted as evidence, a
// point read promoted to hearing, or a set read that a point read could fake.

import test from "node:test";
import assert from "node:assert/strict";

import {
  SENSES,
  addToCounts,
  classify,
  emptyCounts,
  summariseInput,
} from "../owf/plugin/ledger.js";

test("the four evidence channels are named once, with their order", () => {
  assert.deepEqual(SENSES, ["sight", "hearing", "taste", "touch"]);
});

test("read opens sight", () => {
  const verdict = classify("read", { path: "README.md" }, "completed", {});
  assert.deepEqual(verdict.senses, ["sight"]);
  assert.equal(verdict.target, "README.md");
  assert.equal(verdict.ok, true);
});

test("reading the record opens hearing as well as sight", () => {
  const verdict = classify("read", { path: "changes/1.30.1.md" }, "completed", {});
  assert.deepEqual(verdict.senses, ["sight", "hearing"]);
});

test("grep and glob open taste, not sight", () => {
  assert.deepEqual(classify("grep", { pattern: "TODO" }, "completed", {}).senses, ["taste"]);
  assert.deepEqual(classify("glob", { pattern: "**/*.py" }, "completed", {}).senses, ["taste"]);
});

test("fetch and search open hearing", () => {
  assert.deepEqual(classify("webfetch", { url: "https://example.com" }, "completed", {}).senses, [
    "hearing",
  ]);
  assert.deepEqual(classify("websearch", { query: "senses" }, "completed", {}).senses, ["hearing"]);
});

test("a successful shell opens touch and records exit 0", () => {
  const verdict = classify("shell", { command: "printf ok" }, "completed", {
    metadata: { exit: 0, status: "completed" },
    output: { exitCode: 0, output: "ok" },
  });
  assert.deepEqual(verdict.senses, ["touch"]);
  assert.equal(verdict.exit, 0);
  assert.equal(verdict.ok, true);
});

test("a failed shell still opens touch, and ok is false", () => {
  // Measured in P2: the host reports status "completed" for a nonzero exit.
  const verdict = classify("shell", { command: "sh -c 'exit 7'" }, "completed", {
    metadata: { exit: 7 },
    output: { exitCode: 7 },
  });
  assert.deepEqual(verdict.senses, ["touch"]);
  assert.equal(verdict.exit, 7);
  assert.equal(verdict.ok, false);
});

test("git log is hearing; a counted grep is taste", () => {
  assert.deepEqual(classify("shell", { command: "git log -5" }, "completed", {}).senses, [
    "touch",
    "hearing",
  ]);
  assert.deepEqual(classify("shell", { command: "grep -rn TODO src" }, "completed", {}).senses, [
    "touch",
    "taste",
  ]);
});

test("a shell write is recorded apart, never as a sense", () => {
  const verdict = classify("shell", { command: "rm -rf build" }, "completed", {});
  assert.deepEqual(verdict.senses, ["touch"]);
  assert.equal(verdict.wrote, true);
});

test("edit and write are writes, not senses", () => {
  const verdict = classify("edit", { path: "src/app.py" }, "completed", {});
  assert.deepEqual(verdict.senses, []);
  assert.equal(verdict.wrote, true);
});

test("counts aggregate and targets stay distinct", () => {
  const counts = emptyCounts();
  addToCounts(counts, classify("read", { path: "a.md" }, "completed", {}));
  addToCounts(counts, classify("read", { path: "a.md" }, "completed", {}));
  addToCounts(counts, classify("shell", { command: "make test" }, "completed", {}));
  addToCounts(counts, classify("shell", { command: "false" }, "completed", { metadata: { exit: 1 } }));
  assert.equal(counts.calls, 4);
  assert.equal(counts.sight, 2);
  assert.equal(counts.touch, 2);
  assert.equal(counts.failures, 1);
  assert.deepEqual(counts.targets, ["a.md", "make test", "false"]);
});

test("summariseInput keeps no file content", () => {
  assert.deepEqual(summariseInput("read", { path: "a.md", text: "secret" }), { path: "a.md" });
  assert.deepEqual(summariseInput("shell", { command: "printf ok", output: "secret" }), {
    command: "printf ok",
  });
});
