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
