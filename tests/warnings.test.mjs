// The stdin warning's rule (8.9): a `<` without the null device is the hang the source
// measured, and the command is never changed.

import test from "node:test";
import assert from "node:assert/strict";

import { needsStdinFix, stdinWarning } from "../owf/plugin/warnings.js";

test("a heredoc or redirect without the null device is named", () => {
  assert.equal(needsStdinFix("cat <<'EOF' > x\nhi\nEOF"), true);
  assert.equal(needsStdinFix("wc -l < file"), true);
  assert.match(stdinWarning("wc -l < file"), /<\/dev\/null/);
});

test("the null device, or no `<` at all, is silent", () => {
  assert.equal(needsStdinFix("wc -l < file </dev/null"), false);
  assert.equal(needsStdinFix("echo hi"), false);
  assert.equal(stdinWarning("echo hi"), "");
});
