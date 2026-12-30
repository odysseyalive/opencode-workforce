// code-origin — whose code is in this file, said before the next edit.
//
// Ported from `workforce/bin/wf-code-origin` (PreToolUse on Edit/Write). The rule: human code
// decides how new code in a file is written; AI code ranks below it even when newer. The
// source says it before the edit. This port says it after the edit, on the next request,
// because F35's context carrier is the only measured mid-turn channel (F33/F34: an entry and a
// tool result are not). The content of the report is the source's.
//
// FAIL-OPEN: not a git repository, git missing, a timeout, a binary file: no report. Never
// denies. A file not yet committed gets its report from the committed lines only.

import path from "node:path";

import { readProject } from "./files.js";
import { git } from "./git.js";

// A trailer on a line of its own. A subject that talks about the trailer, and a person whose name is
// Claude, counted as AI and moved the date of the first AI commit.
export const AI_MARK = new RegExp("^(?:Co-Authored-By:[ \\t]*Claude\\b(?:[^<\\n\\r\\u2028\\u2029]*<noreply@anthropic\\.com>" +
  "|(?: Code)?(?: (?:Opus|Sonnet|Haiku|Fable|Instant|[0-9.]+))+(?: \\([^)\\n\\r\\u2028\\u2029]*\\))?" +
  "(?: <[^>\\n\\r\\u2028\\u2029]*>)?)[ \\t]*$|Claude-Session:[ \\t]*https://claude\\.ai/" +
  "|(?:[^\\w\\s]{1,4} )?Generated with \\[Claude Code\\](?:\\(|[ \\t]*$))", "im");
// Trailers stand at the end. One message of 1.5 MB held the server for 72 seconds: `^` also matches
// after \r and U+2028, and a part of the pattern ran on past them.
const MAX_MESSAGE = 64 * 1024;
export const NOTE = ".claude/code-origin.json";

export const MAX_READ = 5 * 1024 * 1024;

// The text of a regular file of a bearable size, or null. A clone can bring a link to a device that
// never ends, and this runs inside the server every session shares.
export function readPlain(file, encoding) {
  try {
    return readProject(file, MAX_READ, false, encoding);
  } catch (error) {
    return null; // the edit removed it, or it is not ours to read
  }
}

// {sha: "ai" | "human" | "unknown"} for every commit, from one log. The cutoff is the
// earliest commit carrying a Claude marker: before it the code is human, after it an
// unmarked commit is unknown unless the project settled it in the note.
export function commitOrigins(root, note) {
  const log = git(root, ["log", "--format=%x1e%H%x1f%ct%x1f%B"]);
  if (log === null) return null;
  const commits = [];
  const head = /\x1e([0-9a-f]{40,64})\x1f(\d+)\x1f/g;
  for (let found = head.exec(log); found;) {
    const start = head.lastIndex;
    const next = head.exec(log);
    const end = next ? next.index : log.length;
    const message = log.slice(Math.max(start, end - MAX_MESSAGE), end);
    commits.push([found[1], Number(found[2]), AI_MARK.test(message)]);
    found = next;
  }
  const marked = commits.filter((row) => row[2]).map((row) => row[1]);
  const cutoff = marked.length ? Math.min.apply(null, marked) : null;
  const settled = note === "human" || note === "ai" ? note : "unknown";
  const out = {};
  for (const row of commits) {
    if (row[2]) out[row[0]] = "ai";
    else if (cutoff === null || row[1] < cutoff) out[row[0]] = "human";
    else out[row[0]] = settled;
  }
  return out;
}

export function ranges(lines) {
  const spans = [];
  let start = null;
  let prev = null;
  for (const line of lines) {
    if (start === null) { start = line; prev = line; }
    else if (line === prev + 1) prev = line;
    else { spans.push([start, prev]); start = line; prev = line; }
  }
  if (start !== null) spans.push([start, prev]);
  const shown = spans.slice(0, 8).map((span) =>
    span[0] === span[1] ? String(span[0]) : span[0] + "-" + span[1]);
  return shown.join(", ") + (spans.length > 8 ? ", +" + (spans.length - 8) + " more" : "");
}

// Lines of work before the rest of a file stays unknown.
export const CARRY_BUDGET = 2000000;

// Each line of `lines` between `start` and `end`, with where it stands, or -1 when it repeats.
function once(lines, start, end) {
  const seen = new Map();
  for (let at = start; at < end; at += 1) seen.set(lines[at], seen.has(lines[at]) ? -1 : at);
  return seen;
}

// For each line of `now`, the index of the line of `then` it still is, or -1: a patience diff. The
// same start and end first, then the lines that occur once on both sides and in the same order, then
// the same again in every gap those leave, while the budget lasts. A line in doubt is -1: unknown is
// said, a wrong author is not. Without the gaps, a JSON file of 34,000 lines and 3,000 edits left
// 4,216 lines unknown (`carry_lines` in claude-workforce's wf-code-origin).
export function carryLines(then, now, budget) {
  const out = new Array(now.length).fill(-1);
  const todo = [[0, then.length, 0, now.length]];
  let left = budget === undefined ? CARRY_BUDGET : budget;
  while (todo.length) {
    let [from, a, start, b] = todo.pop();
    while (from < a && start < b && then[from] === now[start]) out[start++] = from++;
    while (a > from && b > start && then[a - 1] === now[b - 1]) out[--b] = --a;
    if (from === a || start === b) continue;
    left -= (a - from) + (b - start);
    if (left < 0) break;
    const before = once(then, from, a);
    // The longest run of pairs that rises on both sides, by patience sorting.
    const piles = [];
    for (const [line, at] of once(now, start, b)) {
      const old = before.get(line);
      if (at < 0 || old === undefined || old < 0) continue;
      let low = 0;
      let high = piles.length;
      while (low < high) {
        const mid = (low + high) >> 1;
        if (piles[mid].old < old) low = mid + 1;
        else high = mid;
      }
      piles[low] = { old, at, left: low ? piles[low - 1] : null };
    }
    if (!piles.length) continue;
    for (let pair = piles[piles.length - 1]; pair; pair = pair.left) {
      out[pair.at] = pair.old;
      todo.push([pair.old + 1, a, pair.at + 1, b]);
      a = pair.old;
      b = pair.at;
    }
    todo.push([from, a, start, b]);
  }
  return out;
}

function linesOf(text) {
  const lines = String(text).split("\n").map((line) => line.replace(/\r$/, ""));
  if (lines[lines.length - 1] === "") lines.pop();
  return lines;
}

// The report for one file, or "" when git holds nothing about it. HEAD is blamed, not the file on
// disk: git runs a project's filters over a working file even when it is unchanged.
export function describeFile(root, rel, origins) {
  // latin1 keeps every byte apart: read as UTF-8, two different bad bytes are the same character, and
  // a changed line counted as committed.
  const text = readPlain(path.join(root, rel), "latin1");
  if (text === null) return "";
  const disk = linesOf(text);
  // The project's blame.ignoreRevsFile gives a line to an earlier author. Only this switch empties
  // the list before git reads the file; `-c blame.ignoreRevsFile=` does neither.
  const blame = git(root, ["blame", "--no-ignore-revs-file", "--no-textconv", "--line-porcelain",
    "HEAD", "--", rel], undefined, "latin1");
  if (blame === null) return "";
  const then = [];
  const kinds = [];
  let sha = null;
  for (const line of blame.split("\n")) {
    const match = /^([0-9a-f]{40,64}) \d+ \d+/.exec(line);
    if (match) { sha = match[1]; continue; }
    if (line.charAt(0) === "\t" && sha) {
      then.push(line.slice(1).replace(/\r$/, ""));
      kinds.push(origins[sha] || "unknown");
    }
  }
  const per = { human: [], ai: [], unknown: [] };
  carryLines(then, disk).forEach((old, at) => per[old < 0 ? "unknown" : kinds[old]].push(at + 1));
  const total = per.human.length + per.ai.length + per.unknown.length;
  if (!total) return "";
  const parts = ["Where the code in " + rel + " came from, by git history: " +
    per.human.length + " human lines, " + per.ai.length + " AI lines, " +
    per.unknown.length + " unknown."];
  if (per.human.length) {
    parts.push("Human lines: " + ranges(per.human) + ". They set how new code in this file " +
      "is written (mechanisms, helpers, error handling, naming, comments) and outrank the " +
      "AI lines even where the AI lines are newer.");
  }
  if (per.ai.length) {
    parts.push("AI lines: " + ranges(per.ai) + ". They rank below any human code in the " +
      "project, and above the AI's own preferences.");
  }
  if (per.unknown.length) {
    parts.push("Unknown lines: " + ranges(per.unknown) + ". Settle them once in " + NOTE +
      " ({\"unmarked_after_ai\": \"human\" | \"ai\"}).");
  }
  return parts.join(" ");
}

// The whole decision for one call: a report, or "" for a path outside git.
export function report(root, rel, note) {
  if (!rel || rel.indexOf("..") === 0) return "";
  if (git(root, ["rev-parse", "--is-inside-work-tree"]) === null) return "";
  const origins = commitOrigins(root, note);
  if (!origins) return "";
  return describeFile(root, rel, origins);
}
