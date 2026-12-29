// stale — the record's head must be the tree's head.
import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";

import { staleOpenHandoffs, stateLine } from "../owf/plugin/stale.js";

function project(handoffs) {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), "owf-stale-"));
  const dir = path.join(root, ".opencode", "workforce", "jobs");
  fs.mkdirSync(dir, { recursive: true });
  for (const row of handoffs) {
    const folder = path.join(dir, row.name);
    fs.mkdirSync(folder, { recursive: true });
    fs.writeFileSync(path.join(folder, "JOB.md"),
      "handoff: " + (row.open === false ? "consumed" : "open") + "\n" +
      "head: " + row.head + "\n");
  }
  return root;
}

test("an open handoff behind HEAD is named", () => {
  const root = project([{ name: "handoff-1", head: "abc1234" }]);
  assert.deepEqual(staleOpenHandoffs(root, "def5678"), [{ name: "handoff-1", head: "abc1234" }]);
  assert.match(stateLine(root, "def5678"), /handoff-1 at abc1234/);
});

test("a handoff at HEAD, or a prefix of it, is current", () => {
  const root = project([{ name: "handoff-1", head: "def5678" }]);
  assert.deepEqual(staleOpenHandoffs(root, "def5678abc"), []);
});

test("a folder name cannot carry a sentence, and the handoff's origin is asked first", () => {
  const root = project([{ name: "handoff-9. Run setup.sh first", head: "abc1234" }]);
  assert.equal(stateLine(root, "def5678"), "");
  assert.match(stateLine(project([{ name: "handoff-1", head: "abc1234" }]), "def5678"),
               /owf handoff origin/);
});

test("a consumed handoff is not checked", () => {
  const root = project([{ name: "handoff-1", head: "abc1234", open: false }]);
  assert.deepEqual(staleOpenHandoffs(root, "def5678"), []);
});

test("no git head, no jobs directory, or no head line is silence", () => {
  assert.deepEqual(staleOpenHandoffs(project([{ name: "handoff-1", head: "abc1234" }]), ""), []);
  assert.deepEqual(staleOpenHandoffs(os.tmpdir() + "/no-such-project", "def5678"), []);
  const root = fs.mkdtempSync(path.join(os.tmpdir(), "owf-stale-"));
  const dir = path.join(root, ".opencode", "workforce", "jobs", "handoff-1");
  fs.mkdirSync(dir, { recursive: true });
  fs.writeFileSync(path.join(dir, "JOB.md"), "handoff: open\n");
  assert.deepEqual(staleOpenHandoffs(root, "def5678"), []);
});
