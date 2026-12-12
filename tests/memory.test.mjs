// The memory note's rules (8.7). The defect: a rule saved to one account's memory is never
// applied in the project another account works.

import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";

import { memoryFiles, note, roots, sha, storeKey, uncarried } from "../owf/plugin/memory.js";

function temp() {
  return fs.mkdtempSync(path.join(os.tmpdir(), "owf-memory-"));
}

test("a project path becomes one store name", () => {
  assert.equal(storeKey("/home/francis/lab/opencode-workforce"),
               "-home-francis-lab-opencode-workforce");
});

test("roots takes the explicit config dir and every ~/.claude* root", () => {
  const home = temp();
  fs.mkdirSync(path.join(home, ".claude"));
  fs.mkdirSync(path.join(home, ".claude-work"));
  fs.mkdirSync(path.join(home, "elsewhere"));
  const found = roots(home, { CLAUDE_CONFIG_DIR: "/tmp/explicit" });
  assert.equal(found.indexOf("/tmp/explicit") !== -1, true);
  assert.equal(found.indexOf(path.join(home, ".claude")) !== -1, true);
  assert.equal(found.indexOf(path.join(home, ".claude-work")) !== -1, true);
  assert.equal(found.some((p) => p.endsWith("elsewhere")), false);
});

test("memoryFiles reads this project's store, never the index", () => {
  const home = temp();
  const dir = path.join(home, ".claude", "projects", storeKey("/p"), "memory");
  fs.mkdirSync(dir, { recursive: true });
  fs.writeFileSync(path.join(dir, "MEMORY.md"), "index");
  fs.writeFileSync(path.join(dir, "rule.md"), "the rule");
  const files = memoryFiles(home, {}, "/p");
  assert.equal(files.length, 1);
  assert.equal(path.basename(files[0]), "rule.md");
});

test("uncarried skips what the ledger records, and one rule copied twice counts once", () => {
  const home = temp();
  for (const account of [".claude", ".claude-work"]) {
    const dir = path.join(home, account, "projects", storeKey("/p"), "memory");
    fs.mkdirSync(dir, { recursive: true });
    fs.writeFileSync(path.join(dir, "same.md"), "the same rule");
  }
  const files = memoryFiles(home, {}, "/p");
  const fresh = uncarried(files, {});
  assert.equal(fresh.length, 1);
  const carried = {};
  carried[fresh[0].path] = fresh[0].sha256;
  assert.equal(uncarried(files, carried).length, 0);
  assert.equal(fresh[0].sha256, sha("the same rule"));
});

test("the note names the rule and the skill", () => {
  const text = note([{ path: "/h/.claude/projects/x/memory/rule.md", sha256: "a" }]);
  assert.match(text, /reconcile-memory/);
  assert.match(text, /memory\/rule\.md/);
});
