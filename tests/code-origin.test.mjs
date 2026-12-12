// The code-origin report's rules (8.8): human code sets how new code is written, AI code
// ranks below it, and a commit after the first AI one is unknown until the note settles it.

import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { execFileSync } from "node:child_process";

import { commitOrigins, ranges, report } from "../owf/plugin/code-origin.js";

function repo() {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), "owf-origin-"));
  const git = (...args) => execFileSync("git", ["-C", root].concat(args), { encoding: "utf8" });
  git("init", "-q");
  git("config", "user.email", "probe@example.com");
  git("config", "user.name", "probe");
  return { root: root, git: git };
}

let clock = 1700000000;

function commit(r, file, text, message) {
  clock += 2;
  fs.writeFileSync(path.join(r.root, file), text);
  r.git("add", file);
  execFileSync("git", ["-C", r.root, "commit", "-q", "-m", message], {
    env: Object.assign({}, process.env, {
      GIT_AUTHOR_DATE: "@" + clock + " +0000",
      GIT_COMMITTER_DATE: "@" + clock + " +0000",
    }),
  });
  return r.git("rev-parse", "HEAD").trim();
}

test("a commit with a Claude marker is AI, an earlier one is human", () => {
  const r = repo();
  commit(r, "a.txt", "one\n", "first");
  commit(r, "a.txt", "two\n", "second\n\nCo-Authored-By: Claude <noreply@anthropic.com>");
  const origins = commitOrigins(r.root, null);
  const kinds = Object.keys(origins).map((sha) => origins[sha]).sort();
  assert.deepEqual(kinds, ["ai", "human"]);
});

test("after the first marked commit, an unmarked one is unknown, or settled by the note", () => {
  const r = repo();
  commit(r, "a.txt", "one\n", "human before");
  commit(r, "a.txt", "two\n", "ai\n\nGenerated with [Claude Code](https://claude.com/claude-code)");
  commit(r, "a.txt", "three\n", "unmarked after");
  const unknown = commitOrigins(r.root, null);
  const settled = commitOrigins(r.root, "human");
  const kinds = Object.keys(unknown).map((sha) => unknown[sha]).sort();
  assert.deepEqual(kinds, ["ai", "human", "unknown"]);
  assert.equal(Object.keys(settled).filter((sha) => settled[sha] === "unknown").length, 0);
});

test("the report names the file, the counts and the priority rule", () => {
  const r = repo();
  commit(r, "a.txt", "one\ntwo\n", "first");
  const text = report(r.root, "a.txt", null);
  assert.match(text, /a\.txt came from/);
  assert.match(text, /outrank the AI lines/);
});

test("outside git the report is silent", () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "owf-nogit-"));
  fs.writeFileSync(path.join(dir, "a.txt"), "one\n");
  assert.equal(report(dir, "a.txt", null), "");
});

test("ranges collapse runs", () => {
  assert.equal(ranges([3, 4, 5, 9]), "3-5, 9");
  assert.equal(ranges([1]), "1");
  assert.equal(ranges([]), "");
});
