// worklist-continue — keep the turn alive while the checklist still has open rows.
//
// The user's direction, 2026-12-12: when the turn ends and the work list still has open
// items, the session is sent one message to continue. This deliberately overrides the
// source's rule that "the asks checklist never blocks" (`wf-widen`, ef16aca), which was
// written for Claude Code's loop; the user asked for the opposite here, so the loop is
// bounded instead of absent.
//
// THE GUARDS ARE THE MECHANISM:
//   * only rows the SESSION wrote (never the fallback, never the gate's channel debt);
//   * `standing` rows never count, because an open-ended instruction has no finish;
//   * a row the user holds, or that waits for his answer, never counts;
//   * a reply that asks the user something is a handoff, not a stop, and is left alone;
//   * a running child does NOT stop it: the caller leaves out the rows the child holds, and the
//     next row is taken. A row that depends on the child is named as the reason for a choice;
//   * at most `MAX_CONTINUES` messages per user turn. The cap does not silently stop: it
//     sends one message that presents the user with the choice, which is the only thing the
//     user allows a stop for.

import { WAITING_WORDS, itemHeld, statusWord } from "./asks.js";

export const MAX_CONTINUES = 25;

// The words a row can close with. `answered` is a finish for an ask that was a question.
export const FINISHED = ["done", "complete", "completed", "closed", "fixed", "shipped",
  "answered", "dropped", "withdrawn", "cancelled", "canceled", "n/a", "not needed",
  "superseded"];

export function itemDone(item) {
  const word = String((item && item.status) || "").trim().toLowerCase().replace(/\.+$/, "");
  return FINISHED.indexOf(word) !== -1;
}

// Whether a row waits for the user: he holds it, or it is a question to him.
export function waitsForUser(item) {
  return itemHeld(item) || WAITING_WORDS.indexOf(statusWord(item)) !== -1;
}

// The rows that owe work: session-written, unfinished, not standing and not waiting for the user.
export function openRows(issue) {
  const items = issue && Array.isArray(issue.items) ? issue.items : [];
  return items.filter((item) => item && !item.channel && item.fallback !== true &&
    typeof item.ask === "string" && item.ask.trim() &&
    // A carried message nobody split (`TRACKED` in asks.js) gets one reminder, never a turn.
    item.status !== "tracked" &&
    !itemDone(item) && !waitsForUser(item) &&
    ["standing", "blocked"].indexOf(String(item.status || "").trim().toLowerCase()) === -1);
}

// A question or an offer is the user's turn, not a stop to continue past.
export const HANDOFF = new RegExp(
  "\\?|\\byour call\\b|\\bunless you\\b|\\bsay the word\\b|\\blet me know\\b|\\bwant me to\\b" +
  "|\\bwhich (?:one|way)\\b|\\bdo you want\\b|\\bshould i\\b", "i");

// The rows to judge: the ledger's record, or the checklist file the session wrote when it has
// rows. The live session showed a turn ending before the absorb landed, so the file is the
// truth for "what the list says now".
export function effectiveIssue(issue, file) {
  if (file && Array.isArray(file.items) && file.items.length) return { items: file.items };
  return issue;
}

// A checklist file is one message's display, and a row can outlive the mark that finished it:
// when a later message's carried list closes the item, only that later file is pruned, and the
// older file keeps saying `open`. The Stop scan then reads the stale file and sends a
// continuation for work already done (measured in this repository on 2026-12-12: the i1 rows
// were answered and done in the ledger while the i1 file still said open). The ledger is the
// record, so a file row whose ask is finished or held there takes the ledger's word. No other
// match moves: an open ledger row never reopens a row the file already closed, and an ask the
// ledger does not hold is left exactly as written.
export function liveItems(file, issue) {
  const rows = file && Array.isArray(file.items) ? file.items : [];
  const record = issue && Array.isArray(issue.items) ? issue.items : [];
  return rows.map((row) => {
    const match = record.find((item) => item && item.ask === row.ask);
    if (!match || !(itemDone(match) || itemHeld(match))) return row;
    return Object.assign({}, row, { status: match.status });
  });
}

// `shouldContinue` answers whether to send the continuation, and with what words.
export function shouldContinue(options) {
  const opts = options || {};
  if (opts.enabled === false) return { continue: false };
  const rows = openRows(opts.issue);
  if (!rows.length) return { continue: false };
  // A question is the user's turn, and it is the ONE stop the user allows. Everything else
  // continues, including while a child runs.
  if (HANDOFF.test(String(opts.reply || "").slice(-400))) return { continue: false };
  const cap = Number(opts.cap) > 0 ? Number(opts.cap) : MAX_CONTINUES;
  const names = rows.map((item) => String(item.ask));
  if (Number(opts.done || 0) >= cap) {
    return {
      continue: true,
      choice: true,
      rows: names,
      reason: "The work list still has " + names.length + " open item(s): " +
        names.join("; ") + ". The continuation cap for this message is reached, so present " +
        "the user with the choice now: continue with the list, or stop. Do not start another " +
        "row in this turn.",
    };
  }
  const runningNote = Number(opts.running) > 0
    ? " A child is still running: name the dependency if this row needs it." : "";
  // TWO TURNS PER ROW: a plan, then the work. The plan turn exists so the gate and the jury
  // see what is about to happen AT A TURN END, before it happens: their continuation can
  // widen the scope or redirect the work instead of judging it after the fact. Without a
  // turn between them there is no moment at which the host can interrupt, because a hook
  // cannot stop a tool call (P23, P24).
  const row = names[0];
  if (String(opts.planned || "") !== row) {
    return {
      continue: true,
      rows: names,
      row: row,
      phase: "plan",
      reason: "The work list has " + names.length + " open item(s). PLAN THIS ASK AND DO " +
        "NOT WORK IT YET: in one line, say in plain words what the user asked for (" + row +
        ") and what you are about to do for it, then stop. No promise opener and no work " +
        "this turn: the gate and jury read this reply at the turn end and can redirect it " +
        "before the work begins." + runningNote,
    };
  }
  return {
    continue: true,
    rows: names,
    row: row,
    phase: "work",
    reason: "The ask you planned is: " + row + ". Do it now, then say what came back and " +
      "update its status in the checklist. Do not start a second ask in this turn: the next " +
      "ask is planned in the next message, so each one is judged before the one after it " +
      "starts. If this ask cannot finish, mark it standing, or present the user with the " +
      "choice." + runningNote,
  };
}
