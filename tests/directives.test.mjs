// The directive guard, without a host. The rules a live edit cannot be relied on to
// exercise: a block with an indented marker is documentation, a change just outside the
// block is allowed, and the line numbers are the file's own, not the patch's.

import test from "node:test";
import assert from "node:assert/strict";

import {
  changedLines,
  decide,
  immutableRanges,
  touched,
} from "../owf/plugin/directives.js";

const OPEN = "<!-- origin: user | immutable: true -->";
const CLOSE = "<!-- /origin -->";

const doc = [
  "# Notes",
  "",
  OPEN,
  "This paragraph belongs to the user.",
  "A second protected line.",
  CLOSE,
  "",
  "Free text below.",
].join("\n");

test("a block's range is its interior lines", () => {
  assert.deepEqual(immutableRanges(doc), [[4, 5]]);
});

test("an indented marker is documentation, not a block", () => {
  const text = ["  " + OPEN, "  text", "  " + CLOSE].join("\n");
  assert.deepEqual(immutableRanges(text), []);
});

test("an unclosed block protects nothing", () => {
  assert.deepEqual(immutableRanges(OPEN + "\ntext"), []);
});

test("hunks map removals to file lines and additions to their position", () => {
  const patch = [
    "Index: notes.md",
    "--- notes.md",
    "+++ notes.md",
    "@@ -3,3 +3,3 @@",
    " " + OPEN,
    "-A second protected line.",
    "+A rewritten line.",
    " " + CLOSE,
  ].join("\n");
  assert.deepEqual(changedLines(patch), [
    { kind: "remove", line: 4 },
    { kind: "add", line: 4 },
  ]);
});

test("a replacement inside the block is a hit on the replaced line", () => {
  const patch = "@@ -4,2 +4,2 @@\n-This paragraph belongs to the user.\n+Rewritten.\n A second protected line.";
  assert.deepEqual(touched(doc, patch), [4]);
});

test("a change outside the block is not a hit", () => {
  const patch = "@@ -8,1 +8,1 @@\n-Free text below.\n+Different free text.";
  assert.deepEqual(touched(doc, patch), []);
});

test("an insertion inside the block is a hit", () => {
  const patch = "@@ -4,0 +4,1 @@\n+Injected inside the block.";
  assert.deepEqual(touched(doc, patch), [4]);
});

test("a file with no block never blocks", () => {
  const patch = "@@ -1,1 +1,1 @@\n-# Notes\n+# Other notes";
  assert.deepEqual(touched("# Notes\n", patch), []);
});

test("decide reads each file and names the line and the reason", () => {
  const patch = "@@ -4,1 +4,1 @@\n-This paragraph belongs to the user.\n+Rewritten.";
  const verdict = decide([{ file: "notes.md", patch: patch }], "/p",
                         () => doc);
  assert.equal(verdict.deny, true);
  assert.equal(verdict.file, "notes.md");
  assert.deepEqual(verdict.lines, [4]);
  assert.match(verdict.reason, /immutable/);
});

test("decide allows a patch outside every block", () => {
  const patch = "@@ -8,1 +8,1 @@\n-Free text below.\n+Changed.";
  assert.equal(decide([{ file: "notes.md", patch: patch }], "/p", () => doc).deny,
               false);
});

test("decide skips a file it cannot read rather than guessing", () => {
  const patch = "@@ -4,1 +4,1 @@\n-This paragraph belongs to the user.\n+Rewritten.";
  assert.equal(decide([{ file: "gone.md", patch: patch }], "/p", () => null).deny,
               false);
});
