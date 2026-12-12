// The heal rules, without a host: only the missing directories are made, never the present
// ones, and the reminder names the marker without restating the blocks.

import test from "node:test";
import assert from "node:assert/strict";

import { DIRS, REMINDER, REMINDER_KEY, ensureDirs } from "../owf/plugin/heal.js";

test("every missing directory is created once", () => {
  const made = [];
  const created = ensureDirs("/p", () => false, (full) => made.push(full));
  assert.equal(created.length, DIRS.length);
  assert.deepEqual(made, created);
  for (const name of DIRS) {
    assert.ok(created.some((full) => full.endsWith("/" + name)),
              "no directory for " + name);
  }
});

test("an existing directory is not created again", () => {
  const made = [];
  const existing = "/p/.opencode/workforce/ledger";
  ensureDirs("/p", (full) => full === existing, (full) => made.push(full));
  assert.equal(made.includes(existing), false);
  assert.equal(made.length, DIRS.length - 1);
});

test("nothing is created when everything exists", () => {
  const made = [];
  assert.deepEqual(ensureDirs("/p", () => true, (full) => made.push(full)), []);
});

test("the reminder names the marker and the closer", () => {
  assert.match(REMINDER, /origin: user/);
  assert.match(REMINDER, /\/origin/);
  assert.match(REMINDER, /immutable/);
});

test("the reminder key is namespaced", () => {
  assert.equal(REMINDER_KEY, "owf.directives");
});
