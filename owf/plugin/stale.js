// stale — does the state record still name the work that landed?
//
// The defect this exists to prevent, measured 2026-12-12: an open handoff said `head: abcef41`
// while the tree was at 616dc25, and only the user's question caught it. The state record is
// the next session's starting point, so a record behind the tree is a lie that costs a turn.
//
// The check is mechanical: every open handoff under `.opencode/workforce/jobs/` names a commit
// in its `head:` line, and that commit must be the tree's HEAD (a short hash is a prefix). The
// plan's Status and a job folder carry dates, not a commit, so this rule does not invent a
// comparison for them: the handoff is the record with the checkable field.
//
// FAIL-OPEN: no git, no jobs directory, a malformed file, an empty head: no line. A state
// reader that wedges a prompt is worse than the staleness it reports.

import fs from "node:fs";
import path from "node:path";
import { execFileSync } from "node:child_process";

import { SAFE_NAME } from "./heal.js";

export const ENTRY_KEY = "owf.stale";

export function gitHead(root) {
  try {
    return execFileSync("git", ["-C", root, "rev-parse", "HEAD"], {
      encoding: "utf8", timeout: 2000, stdio: ["ignore", "pipe", "ignore"],
    }).trim();
  } catch (error) {
    return "";
  }
}

// The open handoffs that name a head other than `head`. Pure, so a test needs no git.
export function staleOpenHandoffs(root, head) {
  if (!head) return [];
  const dir = path.join(root, ".opencode", "workforce", "jobs");
  const stale = [];
  let names = [];
  try {
    names = fs.readdirSync(dir);
  } catch (error) {
    return [];
  }
  for (const name of names) {
    if (!name.startsWith("handoff-") || !SAFE_NAME.test(name)) continue;
    const file = path.join(dir, name, "JOB.md");
    try {
      const text = fs.readFileSync(file, "utf8");
      if (!/^handoff:\s*open\s*$/m.test(text)) continue;
      const found = /^head:\s*([0-9a-f]{7,40})\s*$/m.exec(text);
      if (!found) continue;
      if (head.indexOf(found[1]) !== 0) stale.push({ name: name, head: found[1] });
    } catch (error) {
      // A folder without a readable JOB.md is not a record to compare.
    }
  }
  return stale;
}

// The one line the prompt carries, or "". It asks for the update the record needs.
export function stateLine(root, head) {
  const stale = staleOpenHandoffs(root, head);
  if (!stale.length) return "";
  const names = stale.map((row) => row.name + " at " + row.head).join(", ");
  return "State record stale: the open handoff " + names + " does not name HEAD " +
    head.slice(0, 12) + ". When `owf handoff origin .opencode/workforce/jobs/<name>` prints " +
    "HERE, update that handoff (or fold it into a new one) before the state record is read as " +
    "current; otherwise ask the user first.";
}
