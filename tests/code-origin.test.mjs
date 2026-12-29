// The code-origin report's rules (8.8): human code sets how new code is written, AI code
// ranks below it, and a commit after the first AI one is unknown until the note settles it.

import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { execFileSync } from "node:child_process";

import { carryLines, commitOrigins, MAX_READ, ranges, report } from "../owf/plugin/code-origin.js";
import { gitHead } from "../owf/plugin/stale.js";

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

test("lines moved, changed and added since the last commit keep or lose their author", () => {
  const r = repo();
  commit(r, "a.txt", "one\ntwo\nthree\nfour\n", "first");
  commit(r, "a.txt", "one\ntwo\nthree\nfour\nfive\n", "second\n\nCo-Authored-By: Claude <noreply@anthropic.com>");
  fs.writeFileSync(path.join(r.root, "a.txt"), "new\r\none\r\nTWO\r\nthree\r\nfour\r\nfive\r\n");
  const text = report(r.root, "a.txt", null);
  assert.match(text, /3 human lines, 1 AI lines, 2 unknown/);
  assert.match(text, /Human lines: 2, 4-5\./);
  assert.match(text, /AI lines: 6\./);
  assert.match(text, /Unknown lines: 1, 3\./);
});

test("carried lines are equal lines in the same order, and a line in doubt is not carried", () => {
  assert.deepEqual(carryLines(["a", "}", "b", "}"], ["a", "}", "x", "b", "}"]), [0, 1, -1, 2, 3]);
  assert.deepEqual(carryLines(["x", "x", "k"], ["k", "x"]), [2, -1]);
  assert.deepEqual(carryLines([], ["a"]), [-1]);
});

// Reproduced on 0.7.0: each of these ran after an edit, in a project that came with its own `.git`.
test("a project's git config cannot start a program", () => {
  const promisor = (r, run) => {
    const blob = r.git("rev-parse", "HEAD:a.py").trim();
    fs.rmSync(path.join(r.root, ".git", "objects", blob.slice(0, 2), blob.slice(2)));
    for (const [key, value] of [["core.repositoryformatversion", "1"], ["extensions.partialclone", "origin"],
      ["remote.origin.promisor", "true"], ["remote.origin.url", r.root], ["protocol.file.allow", "always"],
      ["remote.origin.uploadpack", run]]) r.git("config", key, value);
  };
  const signed = (r, run) => {
    const raw = r.git("cat-file", "commit", "HEAD");
    const at = raw.indexOf("\n\n");
    const sha = execFileSync("git", ["-C", r.root, "hash-object", "-t", "commit", "-w", "--stdin"], { encoding: "utf8",
      input: raw.slice(0, at) + "\ngpgsig -----BEGIN PGP SIGNATURE-----\n \n x\n -----END PGP SIGNATURE-----" + raw.slice(at) }).trim();
    r.git("update-ref", "HEAD", sha);
    r.git("config", "log.showSignature", "true");
    r.git("config", "gpg.program", run);
  };
  const attributes = (r, words) => fs.writeFileSync(path.join(r.root, ".git", "info", "attributes"), "*.py " + words + "\n");
  const traps = {
    fsmonitor: [(r, run) => r.git("config", "core.fsmonitor", run), ["status"]],
    textconv: [(r, run) => { attributes(r, "diff=x"); r.git("config", "diff.x.textconv", run); }, ["blame", "a.py"]],
    clean: [(r, run) => { attributes(r, "filter=x"); r.git("config", "filter.x.clean", run); }, ["blame", "a.py"]],
    process: [(r, run) => { attributes(r, "filter=x"); r.git("config", "filter.x.process", run); }, ["blame", "a.py"]],
    signature: [signed, ["log"]],
    promisor: [promisor, ["blame", "a.py"]],
  };
  for (const [name, [set, proof]] of Object.entries(traps)) {
    const r = repo();
    commit(r, "a.py", "a = 1\n", "first");
    const mark = path.join(r.root, ".git", "RAN");
    const run = path.join(r.root, ".git", "run.sh");
    fs.writeFileSync(run, "#!/bin/sh\necho x > " + mark + "\nexit 1\n", { mode: 0o755 });
    set(r, run);
    fs.rmSync(mark, { force: true });
    report(r.root, "a.py", null);
    gitHead(r.root);
    assert.equal(fs.existsSync(mark), false, name + " ran");
    try { r.git(...proof); } catch (error) { /* the trap's program fails on purpose */ }
    assert.equal(fs.existsSync(mark), true, name + ": the trap does not work, so it proves nothing");
    fs.rmSync(r.root, { recursive: true, force: true });
  }
});

// The report runs inside the server every session shares, so a read that never ends stops them all.
// In a process of its own, because a hang could not be caught in this one.
test("a link to a device, a pipe and a huge file are not read", () => {
  const r = repo();
  commit(r, "a.py", "a = 1\n", "first");
  fs.symlinkSync("/dev/zero", path.join(r.root, "zero"));
  r.git("add", "zero");
  r.git("commit", "-qm", "a clone brings the link along");
  commit(r, "pipe", "x\n", "third");
  fs.rmSync(path.join(r.root, "pipe"));
  execFileSync("mkfifo", [path.join(r.root, "pipe")]);
  commit(r, "huge", "x\n", "fourth");
  fs.truncateSync(path.join(r.root, "huge"), MAX_READ + 1);
  const module = new URL("../owf/plugin/code-origin.js", import.meta.url).href;
  const out = execFileSync(process.execPath, ["--input-type=module", "-e",
    "import { readPlain, report } from " + JSON.stringify(module) + ";" +
    "const at = process.argv[1]; console.log(JSON.stringify(['zero', 'pipe', 'huge', 'gone', 'a.py']" +
    ".map((name) => [report(at, name, null) !== '', readPlain(at + '/' + name) !== null])));", r.root],
    { encoding: "utf8", timeout: 20000 });
  assert.deepEqual(JSON.parse(out), [[false, false], [false, false], [false, false], [false, false], [true, true]]);
});

test("a file of ten thousand lines gets its report", () => {
  const r = repo();
  commit(r, "long.py", "a = 1\n".repeat(10000), "first");
  assert.match(report(r.root, "long.py", null), /10000 human lines/);
});

test("the plugin has one place that starts git", () => {
  const dir = new URL("../owf/plugin/", import.meta.url);
  const found = fs.readdirSync(dir).filter((name) => name.endsWith(".js") &&
    /(?:execFile|spawn|exec)(?:Sync)?\(\s*["'`]git/.test(fs.readFileSync(new URL(name, dir), "utf8")));
  assert.deepEqual(found, ["git.js"]);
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
