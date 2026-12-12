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

import { execFileSync } from "node:child_process";

export const AI_MARK = /Co-Authored-By:\s*Claude|Claude-Session:|Generated with \[?Claude Code/i;
export const NOTE = ".claude/code-origin.json";
export const TIMEOUT_MS = 4000;

export function git(root, args) {
  try {
    return execFileSync("git", ["-C", root].concat(args), {
      encoding: "utf8", timeout: TIMEOUT_MS, stdio: ["ignore", "pipe", "ignore"],
    });
  } catch (error) {
    return null;
  }
}

// {sha: "ai" | "human" | "unknown"} for every commit, from one log. The cutoff is the
// earliest commit carrying a Claude marker: before it the code is human, after it an
// unmarked commit is unknown unless the project settled it in the note.
export function commitOrigins(root, note) {
  const log = git(root, ["log", "--format=%x1e%H%x1f%ct%x1f%B"]);
  if (log === null) return null;
  const commits = [];
  for (const record of log.split("\x1e").slice(1)) {
    const parts = record.split("\x1f");
    if (parts.length < 3) continue;
    commits.push([parts[0], Number(parts[1]) || 0, AI_MARK.test(parts[2])]);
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

// The report for one file, or "" when git holds nothing about it.
export function describeFile(root, rel, origins) {
  const blame = git(root, ["blame", "--line-porcelain", "--", rel]);
  if (blame === null) return "";
  const per = { human: [], ai: [], unknown: [] };
  let sha = null;
  let lineno = null;
  for (const line of blame.split("\n")) {
    const match = /^([0-9a-f]{40}) \d+ (\d+)/.exec(line);
    if (match) { sha = match[1]; lineno = Number(match[2]); continue; }
    if (line.charAt(0) === "\t" && sha) {
      let kind = origins[sha] || "unknown";
      if (sha.indexOf("0000000") === 0) kind = "unknown";
      per[kind].push(lineno);
    }
  }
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
