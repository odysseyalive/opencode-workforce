// worklist — the list the user reads, published as an instruction entry.
//
// 5.10, now carrying the source's display rather than a row of channel names. The renderer
// and the checklist rules live in `asks.js` (ported from `wf-task-tag`); this file is the
// entry's name and the one place the plugin calls it, so the key survives a rewrite.
//
// The defect it prevents is the one the user reported: a work list that could not say what
// the turn was working on, because the ask was stored as a digest and the issue had no rows
// of its own.

import { render as renderAsks } from "./asks.js";

export const ENTRY_KEY = "owf.worklist";
export const MAX_ROWS = 20;

// `options` is passed through: `turn` and `current` select this message's issue, `earlier`
// carries the project index's other sessions. An empty list returns "", which the caller
// publishes to clear a stale entry.
export function render(ledger, options) {
  return renderAsks(ledger, options || {});
}
