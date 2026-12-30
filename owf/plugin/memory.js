// memory — a rule saved to Claude memory is applied in the project.
//
// Ported from `workforce/bin/wf-memory` (`SessionStart` half). The defect: the user saves a
// rule to Claude's memory, the property applies to one account's sessions, and the project is
// worked by another session that never sees it. The source names every uncarried rule once,
// in one note, and tells the session to run `reconcile-memory`.
//
// WHAT IS NOT PORTED: the `PostToolUse` half, which notices a memory write mid-turn and tells
// the session to apply it in that turn. F33 and F34 measured that neither an instruction entry
// nor a tool-result mutation reaches the same turn, so it has no carrier here. The SessionStart
// note at least makes the rule visible from the next prompt on.
//
// The ledger is `.opencode/workforce/carried-memory/ledger.json`: path -> content hash of every
// rule already applied. `user` entries and the `MEMORY.md` index are never counted; identical
// copies in two accounts are one rule (compared by hash).

import crypto from "node:crypto";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";

import { readKept, readProject, writeState } from "./files.js";

export const LEDGER = path.join(".opencode", "workforce", "carried-memory", "ledger.json");
export const INDEX = "MEMORY.md";

// A project directory as Claude's store spells it: every non-alphanumeric becomes `-`.
export function storeKey(projectDir) {
  return String(projectDir || "").replace(/[^A-Za-z0-9]/g, "-");
}

// Every config root that may hold a memory store: the explicit one, then `~/.claude*`.
export function roots(home, env) {
  const out = [];
  const explicit = env && env.CLAUDE_CONFIG_DIR;
  if (explicit) out.push(explicit);
  const base = home || os.homedir();
  try {
    for (const name of fs.readdirSync(base)) {
      if (name !== ".claude" && !name.startsWith(".claude-")) continue;
      out.push(path.join(base, name));
    }
  } catch (error) {
    // No home directory listing: the explicit root is all there is.
  }
  return out;
}

export function sha(text) {
  return crypto.createHash("sha256").update(String(text)).digest("hex");
}

// The memory files for this project under every root, `MEMORY.md` excluded.
export function memoryFiles(home, env, projectDir) {
  const key = storeKey(projectDir);
  const out = [];
  for (const root of roots(home, env)) {
    const dir = path.join(root, "projects", key, "memory");
    let names = [];
    try {
      names = fs.readdirSync(dir);
    } catch (error) {
      continue;
    }
    for (const name of names) {
      if (!name.endsWith(".md") || name === INDEX) continue;
      out.push(path.join(dir, name));
    }
  }
  return out;
}

// What the ledger does not record, or records under a different hash. One line per rule,
// and identical hashes are one rule even across accounts.
export function uncarried(files, ledger) {
  const seen = new Set();
  const known = ledger && typeof ledger === "object" ? ledger : {};
  const out = [];
  for (const file of files) {
    let text = "";
    try {
      text = readProject(file);
    } catch (error) {
      continue;
    }
    const digest = sha(text);
    if (known[file] === digest || seen.has(digest)) {
      seen.add(digest);
      continue;
    }
    seen.add(digest);
    out.push({ path: file, sha256: digest });
  }
  return out;
}

export function readLedger(projectDir) {
  try {
    return readKept(path.join(projectDir, LEDGER), (data) => data && typeof data === "object", true);
  } catch (error) {
    return {};
  }
}

export function writeLedger(projectDir, ledger) {
  const file = path.join(projectDir, LEDGER);
  try {
    writeState(file, JSON.stringify(ledger, null, 2) + "\n");
  } catch (error) {
    // A ledger that cannot be written must not fail a prompt.
  }
}

export function note(rows) {
  const names = rows.map((row) => row.path.split(path.sep).slice(-2).join("/"));
  return "A rule saved to Claude memory is not applied in this project yet: " + names.join(", ") +
    ". Run the reconcile-memory skill to carry it into the project; this note lists each " +
    "account's uncarried rule once, and the index and user entries are never counted.";
}
