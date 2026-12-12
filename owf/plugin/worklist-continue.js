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
//   * a reply that asks the user something is a handoff, not a stop, and is left alone;
//   * a running child does NOT stop it: the next row that does not depend on the child is
//     taken, and a row that does depend on it is named as the reason to present a choice;
//   * at most `MAX_CONTINUES` messages per user turn. The cap does not silently stop: it
//     sends one message that presents the user with the choice, which is the only thing the
//     user allows a stop for.

export const MAX_CONTINUES = 25;

// The rows that owe work: session-written, unfinished, and not standing.
export function openRows(issue) {
  const items = issue && Array.isArray(issue.items) ? issue.items : [];
  return items.filter((item) => item && !item.channel && item.fallback !== true &&
    typeof item.ask === "string" && item.ask.trim() &&
    String(item.status || "").trim().toLowerCase() !== "standing" &&
    ["done", "complete", "completed", "closed", "fixed", "shipped", "answered",
     "dropped", "withdrawn", "cancelled", "canceled", "n/a", "not needed", "superseded"]
      .indexOf(String(item.status || "").trim().toLowerCase().replace(/\.+$/, "")) === -1);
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
    ? " A child is still running: take the next row that does not depend on it, and name " +
      "the dependency if the next row does." : "";
  return {
    continue: true,
    rows: names,
    reason: "The work list still has " + names.length + " open item(s): " +
      names.join("; ") + ". Continue with the next one now, and update its status in the " +
      "checklist as you finish it. Do not stop while a row is open; mark a row standing " +
      "only if it has no finish condition, or present the user with the choice if the work " +
      "cannot continue without one." + runningNote,
  };
}
