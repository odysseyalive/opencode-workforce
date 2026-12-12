// worklist — the open work, said to the user as the first text of the reply.
//
// 5.10. The issue record (5.6/5.9) keeps the work; this is the half that shows it. The
// upstream renders `WORK LIST  <id> <title>` and asks the model to say it before anything
// else (`wf-task-tag`, SHOW_LIST). This port has no issue titles on purpose (the ask is
// stored as a digest, never its words), so a row names the kinds the ask was tagged with and
// the channels the issue still owes.
//
// It is delivered as an instruction entry, never as an appended user message: the same
// correction 8.3 needed when the dispatch line put the plugin's words in the user's own text.
// The entry is replaced every prompt, and an empty list puts an empty value so a previous
// turn's rows do not linger.

export const ENTRY_KEY = "owf.worklist";
export const MAX_ROWS = 6;

// One line per open issue that owes something. `items` are the checklist rows the issue
// record already keeps; a spawn row's `ask` is its own label. Returns "" when nothing is owed,
// which is what the caller publishes to clear a stale entry.
export function render(ledger, max) {
  const limit = Number(max) > 0 ? Number(max) : MAX_ROWS;
  const rows = [];
  for (const issue of (ledger && ledger.issues) || []) {
    if (!issue || issue.state !== "open") continue;
    const owed = (issue.items || [])
      .filter((item) => item && item.state === "open" && item.ask)
      .map((item) => String(item.ask));
    if (!owed.length) continue;
    rows.push({
      id: String(issue.id || "?"),
      kinds: (issue.kinds || []).map(String).join(",") || "-",
      owed: owed,
    });
  }
  if (!rows.length) return "";
  const shown = rows.slice(-limit);
  const lines = ["WORK LIST"];
  for (const row of shown) {
    lines.push("  " + row.id + "  " + row.kinds + "  owes " + row.owed.join(", "));
  }
  if (rows.length > shown.length) {
    lines.push("  (" + (rows.length - shown.length) + " older issue(s) not shown)");
  }
  lines.push("Copy the line above and every row below verbatim, as the first text of your " +
             "reply, before anything else. Do not paraphrase, reorder, or add rows: an item " +
             "closes when a later turn opens the channel it names, and an issue closes when " +
             "it owes nothing.");
  return lines.join("\n");
}
