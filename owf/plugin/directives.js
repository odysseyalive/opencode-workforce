// directives — an edit may not rewrite a block the user marked immutable.
//
// 8.1, ported from `wf-protect-directives`. The upstream runs after the write and compares
// the block against a stored hash, so it can only report drift. This port runs in the
// permission hook, before the write, where the edit's own patch (measured, F23) says which
// lines would change. A change inside a block is refused with a message the model reads.
//
// The marker is column 0, because in markdown an indented line is a code block and an
// indented marker is documentation ABOUT the format, not a claim on the file. The upstream
// measured that exact false positive (`wf-protect-directives:53-59`).
//
// What this does NOT do: it does not stamp or hash blocks, and it does not protect a block
// whose file arrives through a tool that carries no patch. A guard that cannot see the
// change says nothing rather than pretending.

import path from "node:path";

import { MAX_STATE, readProject } from "./files.js";

export const OPEN = /^<!--\s*origin:\s*user\b[^>]*immutable:\s*true[^>]*-->$/;
export const CLOSE = /^<!--\s*\/origin\s*-->$/;
const HUNK = /^@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@/;

// Ranges are 1-based inclusive [first, last] over the file's interior lines.
export function immutableRanges(text) {
  const lines = String(text || "").split("\n");
  const ranges = [];
  let open = null;
  for (let index = 0; index < lines.length; index += 1) {
    const line = lines[index];
    if (open === null) {
      if (OPEN.test(line)) open = index;
      continue;
    }
    if (CLOSE.test(line)) {
      ranges.push([open + 2, index]); // interior starts after the opener, ends before the closer
      open = null;
    }
  }
  return ranges;
}

// The lines of the current file a patch would remove, and the positions it would insert at.
export function changedLines(patch) {
  const changes = [];
  let oldLine = 0;
  let replaced = null; // the line a run of additions is rewriting, if any
  for (const line of String(patch || "").split("\n")) {
    const hunk = HUNK.exec(line);
    if (hunk) {
      oldLine = Number(hunk[1]);
      replaced = null;
      continue;
    }
    if (line.startsWith("---") || line.startsWith("+++") || line.startsWith("Index: ")) {
      continue;
    }
    if (line.startsWith("-")) {
      changes.push({ kind: "remove", line: oldLine });
      replaced = oldLine;
      oldLine += 1;
      continue;
    }
    if (line.startsWith("+")) {
      // An addition after a removal rewrites that line; a bare insertion sits at the
      // line the hunk's old counter has reached.
      changes.push({ kind: "add", line: replaced === null ? oldLine : replaced });
      continue;
    }
    if (line.startsWith(" ")) {
      oldLine += 1;
      replaced = null;
    }
  }
  return changes;
}

// The lines a patch would change that fall inside an immutable block.
export function touched(text, patch) {
  const ranges = immutableRanges(text);
  if (!ranges.length) return [];
  const hits = [];
  for (const change of changedLines(patch)) {
    for (const range of ranges) {
      if (change.line >= range[0] && change.line <= range[1] &&
          hits.indexOf(change.line) === -1) {
        hits.push(change.line);
        break;
      }
    }
  }
  return hits.sort((left, right) => left - right);
}

// Verdict over the evaluation's file list, with the file reader injected so it is testable.
export function decide(files, root, read) {
  for (const entry of files || []) {
    if (!entry || !entry.file || !entry.patch) continue;
    const full = path.isAbsolute(entry.file)
      ? entry.file : path.join(root, entry.file);
    const text = read(full);
    if (text === null) continue;
    const hits = touched(text, entry.patch);
    if (hits.length) {
      return {
        deny: true,
        file: entry.file,
        lines: hits,
        reason: "the edit would change line(s) " + hits.join(", ") + " of " + entry.file +
          ", inside a block the user marked `<!-- origin: user | immutable: true -->`. " +
          "Do not retry this edit. Edit around the block, or state in one line why the " +
          "block itself must change and let the user make that edit.",
      };
    }
  }
  return { deny: false };
}

export function readFile(full) {
  try {
    // The larger cap: a file this does not read is one whose blocks it does not guard.
    return readProject(full, MAX_STATE);
  } catch (error) {
    return null;
  }
}
