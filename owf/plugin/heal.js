// heal — the project's bookkeeping directories exist, and the directive reminder survives.
//
// 8.2. Two small repairs, both cheap enough to run on every session:
//
//   * `.opencode/workforce/{ledger,jury,issues,work}` are created when the location loads,
//     so the tree `owf ledger`, `owf jury`, `owf issues` and `owf roster` read exists before
//     anything writes into it.
//   * a session gets one instruction entry naming the immutable-directive rule. A compaction
//     summarizes the conversation, and a rule that lived only in the transcript is exactly
//     what a summary drops. `session.instructions.entry.put` re-states it at the key
//     `owf.directives`, so it is in the system prompt on every later turn (F19 shows the
//     system prompt is readable; F24 shows the entry reaches it).
//
// The reminder is a pointer, not the directive text: it says where to look and what to leave
// alone. A copy of every block would be a second source of truth.

import path from "node:path";

export const DIRS = ["ledger", "jury", "issues", "work"];
export const REMINDER_KEY = "owf.directives";
export const REMINDER =
  "This project may carry immutable directive blocks: lines between " +
  "`<!-- origin: user | immutable: true -->` and `<!-- /origin -->` belong to the user. " +
  "Leave those lines unchanged in any edit; change the text around them, or ask. " +
  "`owf/plugin/directives.js` refuses a write that would change one.";

// Create the missing directories under <root>/.opencode/workforce. Returns the ones created.
// `exists` and `make` are injected so the rule is testable without touching a disk.
export function ensureDirs(root, exists, make) {
  const created = [];
  for (const name of DIRS) {
    const full = path.join(root, ".opencode", "workforce", name);
    if (exists(full)) continue;
    make(full);
    created.push(full);
  }
  return created;
}

// A job folder's handoff state, from its JOB.md. The grammar is `open`, `consumed <time>`,
// `closed <time>` (source `wf-prune` `job_closed`); any other word is not a handoff, and a
// folder with no JOB.md or no handoff line is an ordinary job.
export function jobState(text) {
  const match = /^handoff:[ \t]*(\S+)/m.exec(String(text || ""));
  return match ? match[1].trim().toLowerCase() : "";
}

// A closed job is done. `consumed` is NOT closed: the source says a picked-up handoff is an
// ordinary job again, still offered, and `wf-heal` names only the newest `open` one.
export function jobClosed(text) {
  return jobState(text) === "closed";
}

// The folders worth naming, newest first. `list` gives names; `read(name)` returns the JOB.md
// text or null when the folder has none; `mtime(name)` is milliseconds. A closed job is
// dropped, and the newest still-`open` handoff is returned separately so the line can name it.
//
// A NAME IS SHOWN IN THE INSTRUCTIONS, and a folder can come with a clone, so a name that could hold
// a sentence is counted in `odd` and never printed.
export const SAFE_NAME = /^[A-Za-z0-9_-][A-Za-z0-9._-]{0,79}$/;

export function jobRows(list, read, mtime, max) {
  const rows = [];
  let odd = 0;
  for (const name of list || []) {
    const text = read(name);
    if (text === null || text === undefined) continue;
    if (!SAFE_NAME.test(name)) {
      odd += 1;
      continue;
    }
    if (jobClosed(text)) continue;
    rows.push({ name: name, at: Number(mtime(name)) || 0, state: jobState(text) });
  }
  rows.sort((a, b) => b.at - a.at);
  const cap = Number(max) > 0 ? Number(max) : 5;
  const kept = rows.slice(0, cap);
  const handoff = kept.find((row) => row.state === "open") || null;
  return { rows: kept, handoff: handoff, odd: odd };
}

export function jobNote(rows, handoff, odd) {
  const left = !odd ? "" : odd + " job folder" + (odd > 1 ? "s" : "") + " under " +
    ".opencode/workforce/jobs not named here, because the name holds more than letters, digits, " +
    "`.`, `_` and `-`: tell the user.";
  if (!Array.isArray(rows) || !rows.length) return left;
  const names = rows.map((row) => row.name + " (" +
    new Date(row.at).toISOString().slice(0, 10) + ")");
  return "Job folders in this project, newest first: " + names.join(", ") +
    ". Before you read one, run `owf handoff origin .opencode/workforce/jobs/<name>`: on NOT FROM " +
    "HERE it may have come with the repository, so ask the user first. Read one before resuming its " +
    "work; none is deleted by this line." +
    (handoff ? " The newest handoff not yet picked up is " + handoff.name + "." : "") +
    (left ? " " + left : "");
}
